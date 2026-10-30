/** Pure analytics. Monetary values remain integer centavos until display. */
export const STATUS_ORDER = ['delivered','shipped','processing','approved','created','invoiced','canceled','unavailable'];
export const EXCLUDED = new Set(['canceled','unavailable']);
const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;
export function isDate(value) {
  return typeof value === 'string' && ISO_DATE.test(value) && !Number.isNaN(Date.parse(value+'T00:00:00Z')) && new Date(value+'T00:00:00Z').toISOString().slice(0,10)===value;
}
export function validateRange(start,end) {
  if (!isDate(start)||!isDate(end)) throw new Error('Choose valid start and end dates.');
  if (start>end) throw new Error('Start date must be on or before end date.');
}
export function previousRange(start,end) {
  validateRange(start,end);
  const from=Date.parse(start+'T00:00:00Z'),to=Date.parse(end+'T00:00:00Z');
  const length=to-from+86400000;
  return {start:new Date(from-length).toISOString().slice(0,10),end:new Date(from-86400000).toISOString().slice(0,10)};
}
export function validateDataset(data) {
  if (data?.meta?.mode!=='sample'||!Array.isArray(data.orders)||!Array.isArray(data.sellers)) throw new Error('The sample dataset is incomplete.');
  const sellers=new Set(data.sellers.map(s=>s.id));const ids=new Set();
  for (const order of data.orders) {
    if (!isDate(order.purchaseDate)||!STATUS_ORDER.includes(order.status)||!Array.isArray(order.items)||!order.items.length||ids.has(order.id)) throw new Error('An order in the sample dataset is invalid.');
    ids.add(order.id);
    for (const item of order.items) {
      if (!sellers.has(item.sellerId)||![item.priceCents,item.freightCents].every(v=>Number.isSafeInteger(v)&&v>=0)) throw new Error('An item in the sample dataset is invalid.');
      if (item.category!==undefined && (typeof item.category!=='string'||!item.category.trim())) throw new Error('An item category in the sample dataset is invalid.');
    }
  }
  if (!isDate(data.meta.start)||!isDate(data.meta.end)||data.meta.start>data.meta.end) throw new Error('Dataset coverage is invalid.');
  return data;
}
export function aggregate(data,start,end) {
  validateRange(start,end);
  const selected=data.orders.filter(o=>o.purchaseDate>=start&&o.purchaseDate<=end);
  const eligible=selected.filter(o=>!EXCLUDED.has(o.status));
  const statusCounts=Object.fromEntries(STATUS_ORDER.map(s=>[s,0]));
  for (const order of selected) statusCounts[order.status]++;
  const sellers=new Map(data.sellers.map(s=>[s.id,{...s,gmvCents:0,freightCents:0,orderCount:0}]));
  const categories=new Map();
  const regions=new Map();
  const months=new Map();
  for (let cursor=new Date(start.slice(0,7)+'-01T00:00:00Z');cursor.toISOString().slice(0,7)<=end.slice(0,7);cursor.setUTCMonth(cursor.getUTCMonth()+1)) {
    if (months.size>=120) throw new Error('Choose a range of 10 years or less.');
    const key=cursor.toISOString().slice(0,7);months.set(key,{month:key,gmvCents:0,orderCount:0});
  }
  let gmvCents=0,freightCents=0;
  for (const order of eligible) {
    const month=months.get(order.purchaseDate.slice(0,7));month.orderCount++;
    const seen=new Set();
    for (const item of order.items) {
      gmvCents+=item.priceCents;freightCents+=item.freightCents;month.gmvCents+=item.priceCents;
      const seller=sellers.get(item.sellerId);seller.gmvCents+=item.priceCents;seller.freightCents+=item.freightCents;
      const category=item.category||'Uncategorized';
      categories.set(category,(categories.get(category)||0)+item.priceCents);
      regions.set(seller.state,(regions.get(seller.state)||0)+item.priceCents);
      if (!seen.has(seller.id)) {seller.orderCount++;seen.add(seller.id);}
    }
  }
  return {start,end,totalOrders:selected.length,eligibleOrders:eligible.length,gmvCents,freightCents,
    aovCents:eligible.length?gmvCents/eligible.length:null,
    cancellationRate:selected.length?statusCounts.canceled/selected.length:null,statusCounts,
    months:[...months.values()],categories:[...categories].map(([name,gmvCents])=>({name,gmvCents})).sort((a,b)=>b.gmvCents-a.gmvCents||a.name.localeCompare(b.name)),
    regions:[...regions].map(([state,gmvCents])=>({state,gmvCents})).sort((a,b)=>b.gmvCents-a.gmvCents||a.state.localeCompare(b.state)),sellers:[...sellers.values()].filter(s=>s.orderCount).sort((a,b)=>b.gmvCents-a.gmvCents||a.name.localeCompare(b.name))};
}
export function comparison(data,start,end) {
  const range=previousRange(start,end);
  if (range.start<data.meta.start||range.end>data.meta.end) return null;
  return aggregate(data,range.start,range.end);
}
export function monthlyCsv(summary,mode='sample') {
  if(!['sample','postgresql'].includes(mode))throw new Error('Unknown export source');
  const lines=[['data_mode','month','eligible_orders','gmv_brl','average_order_value_brl'],...summary.months.map(m=>[mode,m.month,m.orderCount,(m.gmvCents/100).toFixed(2),m.orderCount?(m.gmvCents/100/m.orderCount).toFixed(2):''])];
  return lines.map(row=>row.join(',')).join('\r\n');
}


/** Sort positive seller GMV and find the minimum seller count reaching a threshold. */
export function sellerPareto(sellers, threshold=.8) {
  if (!(threshold>0&&threshold<=1)) throw new Error('Pareto threshold must be between 0 and 1.');
  const sorted=sellers.filter(s=>s.gmvCents>0).map(s=>({...s})).sort((a,b)=>b.gmvCents-a.gmvCents||a.id.localeCompare(b.id));
  const total=sorted.reduce((sum,s)=>sum+s.gmvCents,0);let cumulative=0;
  const rows=sorted.map((seller,index)=>{
    cumulative+=seller.gmvCents;
    return {...seller,rank:index+1,share:seller.gmvCents/total,cumulativeShare:cumulative/total};
  });
  const reaching=rows.findIndex(row=>row.cumulativeShare>=threshold);
  return {rows,totalGmvCents:total,threshold,sellersToThreshold:reaching<0?0:reaching+1,
    sellerFraction:rows.length&&reaching>=0?(reaching+1)/rows.length:0};
}
const monthIndex=value=>Number(value.slice(0,4))*12+Number(value.slice(5,7))-1;
/** First eligible purchase is found from ALL history, before applying cohort-acquisition filters. */
export function buyerCohorts(data,start,end,horizon=12) {
  validateRange(start,end);
  if (!Number.isInteger(horizon)||horizon<1||horizon>24) throw new Error('Cohort horizon must be 1 to 24 months.');
  const observationEnd=data.meta.observationEnd||data.meta.end;
  if (!isDate(observationEnd)) throw new Error('Invalid observation cutoff.');
  const history=new Map();
  for (const order of data.orders) {
    if(EXCLUDED.has(order.status)||order.purchaseDate>observationEnd) continue;
    if(typeof order.buyerId!=='string'||!order.buyerId.trim()) throw new Error('Canonical buyer identities are required for cohorts.');
    let buyer=history.get(order.buyerId);
    if(!buyer){buyer={first:order.purchaseDate,orders:0,months:new Set()};history.set(order.buyerId,buyer);}
    if(order.purchaseDate<buyer.first)buyer.first=order.purchaseDate;
    buyer.orders++;buyer.months.add(order.purchaseDate.slice(0,7));
  }
  const groups=new Map();let buyers=0,repeatBuyers=0;
  for (const buyer of history.values()) {
    if(buyer.first<start||buyer.first>end)continue;
    const cohort=buyer.first.slice(0,7);
    if(!groups.has(cohort))groups.set(cohort,{month:cohort,size:0,counts:Array(horizon).fill(0)});
    const group=groups.get(cohort);group.size++;buyers++;if(buyer.orders>1)repeatBuyers++;
    for(const month of buyer.months){const age=monthIndex(month)-monthIndex(cohort);if(age>=0&&age<horizon)group.counts[age]++;}
  }
  const observationMonth=observationEnd.slice(0,7);
  const cutoff=new Date(observationEnd+'T00:00:00Z');
  const completeMonth=cutoff.getUTCDate()===new Date(Date.UTC(cutoff.getUTCFullYear(),cutoff.getUTCMonth()+1,0)).getUTCDate();
  const rows=[...groups.values()].sort((a,b)=>a.month.localeCompare(b.month)).map(group=>({...group,
    cells:group.counts.map((count,age)=>{
      const observed=monthIndex(group.month)+age<=monthIndex(observationEnd);
      const partial=observed&&!completeMonth&&monthIndex(group.month)+age===monthIndex(observationMonth);
      return {age,count:observed?count:null,rate:observed?count/group.size:null,partial};
    })}));
  return {rows,buyers,repeatBuyers,repeatRate:buyers?repeatBuyers/buyers:null,observationEnd,horizon};
}
export function qualityCsv(report) {
  const quote=value=>{
    let text=String(value??'');if(/^[=+@-]/.test(text))text="'"+text;
    return /[",\r\n]/.test(text)?'"'+text.replaceAll('"','""')+'"':text;
  };
  return [['data_source','run_id','run_status','reason','severity','event_count'],
    ...report.reasons.map(r=>['actual_local_ingestion_report',report.run_id,report.status,r.reason,r.severity,r.count])]
    .map(row=>row.map(quote).join(',')).join('\r\n');
}

/** Adjacent rank bands retain all seller GMV; threshold counts still use individual sellers. */
export function paretoBins(rows,limit=30){
 if(!Number.isInteger(limit)||limit<1)throw new Error('Invalid Pareto plot limit');
 const step=Math.ceil(rows.length/limit)||1;
 const bins=[];
 for(let start=0;start<rows.length;start+=step){
  const group=rows.slice(start,start+step),last=group.at(-1),first=group[0];
  bins.push({...last,firstRank:first.rank,gmvCents:group.reduce((n,r)=>n+r.gmvCents,0),
   name:group.length===1?first.name:`Ranks ${first.rank}-${last.rank}`,
   label:group.length===1?(rows.length>20?String(first.rank):first.name.split(' ')[0]):`${first.rank}-${last.rank}`});
 }
 return bins;
}

/** Keep a readable donut while retaining all real category GMV in an explicit remainder. */
export function categorySegments(categories,limit=5){
 if(categories.length<=limit)return categories;
 return [...categories.slice(0,limit-1),{name:'Other categories (grouped)',gmvCents:categories.slice(limit-1).reduce((n,row)=>n+row.gmvCents,0)}];
}
