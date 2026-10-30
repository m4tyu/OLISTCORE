import { aggregate, comparison, monthlyCsv, validateDataset, validateRange, STATUS_ORDER, sellerPareto, buyerCohorts, qualityCsv, paretoBins, categorySegments } from './analytics.mjs';
import { QualityPanel } from './quality.mjs';
import { LiveInsights } from './live.mjs';

const paths={
 users:'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M22 21v-2a4 4 0 0 0-3-3.9 M16 3.1a4 4 0 0 1 0 7.8',
 refresh:'M20 7V3l-4 4 M20 7a9 9 0 1 0 1 7',
 overview:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 store:'M3 10v11h18V10 M2 3h20l-2 7a3 3 0 0 1-4 0 3 3 0 0 1-4 0 3 3 0 0 1-4 0 3 3 0 0 1-4 0L2 3 M9 21v-7h6v7',
 shield:'M12 3 3 7v5c0 5 9 9 9 9s9-4 9-9V7l-9-4 M8 12l3 3 5-6',
 layers:'m12 3 10 5-10 5L2 8l10-5 M2 12l10 5 10-5 M2 16l10 5 10-5',
 chevrons:'m8 9 4-4 4 4 M8 15l4 4 4-4',info:'M12 11v6 M12 7h.01 M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0',
 download:'M12 3v12 m-5-5 5 5 5-5 M4 15v6h16v-6',calendar:'M4 5h16v16H4z M8 3v4 M16 3v4 M4 10h16',
 chevron:'m7 10 5 5 5-5',flask:'M9 3h6 M10 3v7L4 20h16l-6-10V3 M8 15h8',
 activity:'M3 12h4l3-8 4 16 3-8h4',close:'m6 6 12 12 M6 18 18 6',search:'M15 15l6 6 M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0',
 alert:'m12 3 10 18H2L12 3 M12 9v5 M12 17h.01',cart:'M3 3h2l3 12h11l3-8H6 M9 21h.01 M19 21h.01',
 wallet:'M3 6h17v15H3z M3 6l14-4v4 M16 12h6v5h-6z',trend:'m3 17 6-6 4 4 8-10 M15 5h6v6',cancel:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0 M8 8l8 8 M16 8l-8 8'
};
const icon=name=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[name]||paths.info}"/></svg>`;
document.querySelectorAll('[data-icon]').forEach(el=>el.innerHTML=icon(el.dataset.icon));
const $=id=>document.getElementById(id);
const escape=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money=cents=>new Intl.NumberFormat('en-US',{style:'currency',currency:'BRL',minimumFractionDigits:2,maximumFractionDigits:2}).format(cents/100);
const number=value=>new Intl.NumberFormat('en-US').format(value);
const percent=value=>value===null?'—':(value*100).toFixed(1)+'%';
const dateLabel=value=>new Date(value+'T12:00:00Z').toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'});
const monthLabel=value=>new Date(value+'-01T12:00:00Z').toLocaleDateString('en-US',{month:'short',year:'numeric',timeZone:'UTC'});
const statusColors={delivered:'#ff8800',shipped:'#ffb259',processing:'#e6ba7c',approved:'#d6bca0',created:'#babcc5',invoiced:'#a8bfc5',canceled:'#c87d7b',unavailable:'#d9dadd'};
const avatarColors=[['#fff0de','#b96b12'],['#f0ede7','#8d7962'],['#fcebe0','#b77854'],['#f1eaf3','#9b7ca7'],['#e9eff1','#7b929a']];
const state={data:null,start:'2018-01-01',end:'2018-08-31',chart:'gmv',page:'overview',summary:null,search:'',busy:false};
const pageInfo={overview:['Overview','Marketplace overview','Your marketplace at a glance. Clear metrics, better decisions.'],sellers:['Seller analytics','Seller analytics','Understand the contributors behind your marketplace performance.'],cohorts:['Buyer cohorts','Do buyers come back?','Explore monthly activity after the first eligible purchase.'],quality:['Data quality','Quality, from the source','Actual ingestion reports, with traceable counts and transparent scope.']};
let resizeTimer,toastTimer,loadController;
const live=new LiveInsights(render,()=>{if(state.page==='quality')location.hash='overview';});
const actualView=()=>live.enabled&&['overview','sellers','cohorts'].includes(state.page);

function announce(message){$('announcement').textContent=message;}
function toast(message){$('toast').textContent=message;$('toast').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').hidden=true,4000);}
function datePanel(open){$('date-panel').hidden=!open;$('date-toggle').setAttribute('aria-expanded',String(open));if(open){document.querySelectorAll('[data-preset]').forEach(button=>button.hidden=actualView()&&button.dataset.preset!=='2018');$('date-start').value=state.start;$('date-end').value=state.end;$('date-error').textContent='';$('date-start').focus();}else $('date-toggle').focus();}
function changeBadge(current,previous,{rate=false,inverse=false}={}){
 if(previous===null||current===null) return '<span class="change-badge neutral">—</span><span>No comparable period</span>';
 if(previous===0&&!rate) return '<span class="change-badge neutral">—</span><span>Prior period was zero</span>';
 const delta=rate?(current-previous)*100:(current-previous)/previous*100;
 const good=inverse?delta<=0:delta>=0;
 return `<span class="change-badge ${good?'':'negative'}">${delta>=0?'↗':'↘'} ${Math.abs(delta).toFixed(1)}${rate?' pp':'%'}</span><span>vs. previous period</span>`;
}
function renderKpis(summary){
 const prior=actualView()?summary.previous:comparison(state.data,state.start,state.end);
 const cards=[
 ['Booked GMV',money(summary.gmvCents),'wallet','Item prices only; excludes freight and canceled/unavailable orders.',summary.gmvCents,prior?.gmvCents??null,false,false,'currency'],
 ['Eligible orders',number(summary.eligibleOrders),'cart','Distinct orders in the same scope as booked GMV.',summary.eligibleOrders,prior?.eligibleOrders??null,false,false,''],
 ['Average order value',summary.aovCents===null?'—':money(summary.aovCents),'trend','Booked GMV divided by eligible order count.',summary.aovCents,prior?.aovCents??null,false,false,'currency'],
 ['Cancellation rate',percent(summary.cancellationRate),'cancel','Canceled orders divided by all orders purchased in the selected range.',summary.cancellationRate,prior?.cancellationRate??null,true,true,'']
 ];
 $('kpi-grid').innerHTML=cards.map(([label,value,name,definition,current,previous,rate,inverse,style])=>`<article class="kpi-card"><div class="kpi-head"><span class="kpi-label-wrap">${label}<span class="metric-info" tabindex="0" role="img" aria-label="${definition}" title="${definition}">${icon('info')}</span></span><span class="kpi-icon">${icon(name)}</span></div><div class="kpi-value ${style}">${value}</div><div class="kpi-bottom" title="${prior?`${dateLabel(prior.start)} – ${dateLabel(prior.end)}`:'A complete previous period is not available in the selected source.'}">${changeBadge(current,previous,{rate,inverse})}</div></article>`).join('');
}
function renderChart(){
 const summary=state.summary;if(!summary)return;
 const isGmv=state.chart==='gmv';
 $('trend-total').textContent=isGmv?money(summary.gmvCents):number(summary.eligibleOrders);
 $('trend-unit').textContent=isGmv?'Total booked GMV':'Total eligible orders';
 $('chart-legend-label').textContent=isGmv?'Monthly GMV':'Monthly eligible orders';
 $('chart-footnote').textContent=isGmv?'Item prices only. Canceled and unavailable orders are excluded.':'Distinct orders. Canceled and unavailable orders are excluded.';
 document.querySelectorAll('[data-chart]').forEach(button=>{const active=button.dataset.chart===state.chart;button.classList.toggle('selected',active);button.setAttribute('aria-pressed',String(active));});
 const container=$('chart-container');const width=Math.max(container.clientWidth,280),height=container.clientHeight;
 const left=57,right=23,top=18,bottom=37,plotW=width-left-right,plotH=height-top-bottom;
 const values=summary.months.map(m=>isGmv?m.gmvCents:m.orderCount);
 const rawMax=Math.max(...values,1);const step=Math.pow(10,Math.floor(Math.log10(rawMax)));const max=Math.ceil(rawMax/step*1.12)*step;
 const points=values.map((value,i)=>({x:left+(values.length===1?plotW/2:i/(values.length-1)*plotW),y:top+plotH-(value/max)*plotH,value,month:summary.months[i].month}));
 const path=points.map((p,i)=>`${i?'L':'M'} ${p.x.toFixed(2)} ${p.y.toFixed(2)}`).join(' ');
 const area=points.length?`${path} L ${points.at(-1).x} ${top+plotH} L ${points[0].x} ${top+plotH} Z`:'';
 const tickLabel=value=>isGmv?'R$ '+new Intl.NumberFormat('en-US',{notation:'compact',maximumFractionDigits:0}).format(value/100):number(Math.round(value));
 let grid='';for(let i=0;i<=4;i++){const y=top+plotH-i/4*plotH;grid+=`<line class="chart-grid" x1="${left}" x2="${width-right}" y1="${y}" y2="${y}"/><text class="axis-label" text-anchor="end" x="${left-12}" y="${y+3}">${tickLabel(max*i/4)}</text>`;}
 const every=Math.max(1,Math.ceil(points.length/(width<440?4:9)));
 const ticks=points.map((p,i)=>(i%every===0||i===points.length-1)?`<text class="axis-label" text-anchor="${i===0?'start':i===points.length-1?'end':'middle'}" x="${p.x}" y="${height-9}">${new Date(p.month+'-01T12:00:00Z').toLocaleDateString('en-US',{month:'short',year:points.length>12?'2-digit':undefined,timeZone:'UTC'})}</text>`:'').join('');
 const dots=points.map((p,i)=>`<g class="point-group" tabindex="0" role="img" aria-label="${monthLabel(p.month)}: ${isGmv?money(p.value):number(p.value)+' orders'}" data-point="${i}"><circle class="point-target" cx="${p.x}" cy="${p.y}" r="16"/><circle class="chart-point" cx="${p.x}" cy="${p.y}" r="3.4"/></g>`).join('');
 container.innerHTML=`<svg viewBox="0 0 ${width} ${height}" role="group" aria-label="${isGmv?'Booked GMV':'Eligible orders'} by UTC purchase month. Focus a point for its value."><defs><linearGradient id="chart-fill" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stop-color="#ff8800" stop-opacity=".18"/><stop offset="100%" stop-color="#ff8800" stop-opacity=".015"/></linearGradient></defs>${grid}<path d="${area}" fill="url(#chart-fill)"/><path d="${path}" class="trend-line"/>${dots}${ticks}</svg><div id="chart-tooltip" class="chart-tooltip" hidden></div>`;
 container.querySelectorAll('[data-point]').forEach(group=>{const point=points[Number(group.dataset.point)];const show=()=>{const tip=$('chart-tooltip');tip.innerHTML=`<small>${monthLabel(point.month)}</small><strong>${isGmv?money(point.value):number(point.value)+' orders'}</strong>`;tip.hidden=false;tip.style.left=Math.max(4,Math.min(width-155,point.x-60))+'px';tip.style.top=Math.max(0,point.y-62)+'px';};group.addEventListener('pointerenter',show);group.addEventListener('focus',show);group.addEventListener('pointerleave',()=>{$('chart-tooltip').hidden=true;});group.addEventListener('blur',()=>{$('chart-tooltip').hidden=true;});});
}
function sellerTable(rows,full=false){
 if(!rows.length)return '<div class="no-sellers">No sellers match this search.</div>';
 const total=state.summary.gmvCents;
 return `<table><caption class="sr-only">${full?'All':'Top'} sellers by booked GMV, excluding canceled and unavailable orders</caption><thead><tr><th scope="col">Seller</th>${full?'<th scope="col">State</th>':''}<th scope="col" class="number">Orders</th><th scope="col" class="number">GMV</th>${full?'<th scope="col" class="number">Freight</th>':''}<th scope="col" class="number">Share</th></tr></thead><tbody>${rows.map((seller,i)=>{const colors=avatarColors[i%avatarColors.length],share=total?seller.gmvCents/total:0;return `<tr><td><div class="seller-identity"><span class="seller-avatar" style="background:${colors[0]};color:${colors[1]}">${escape(seller.name.split(' ').map(s=>s[0]).slice(0,2).join(''))}</span><div><strong>${escape(seller.name)}</strong><small>${escape(seller.state)} · ${actualView()?'PostgreSQL seller':'Sample seller'}</small></div></div></td>${full?`<td>${escape(seller.state)}</td>`:''}<td class="number">${number(seller.orderCount)}</td><td class="number gmv-cell">${money(seller.gmvCents)}</td>${full?`<td class="number">${money(seller.freightCents)}</td>`:''}<td><div class="share-cell"><span>${percent(share)}</span><span class="share-track" aria-hidden="true"><i style="width:${Math.max(0,Math.min(100,share*100))}%"></i></span></div></td></tr>`;}).join('')}</tbody></table>`;
}
function renderSellers(){
 const rows=state.summary.sellers.filter(s=>(s.name+' '+s.state).toLowerCase().includes(state.search.toLowerCase()));
 $('all-sellers-table').innerHTML=sellerTable(rows.slice(0,100),true);$('seller-results').textContent=`Showing ${Math.min(100,rows.length)} of ${rows.length} matching sellers (${state.summary.sellers.length} total). CSV includes all matches.`;
}
function renderStatuses(summary){
 const total=summary.totalOrders;
 $('status-summary').innerHTML=`<div class="status-overview"><strong>${number(total)}</strong><span>orders in this purchase range</span></div><div class="status-stack" role="img" aria-label="Order status distribution for ${number(total)} orders">${STATUS_ORDER.map(status=>`<span style="width:${(total?summary.statusCounts[status]/total*100:0)}%;background:${statusColors[status]}" title="${status}: ${summary.statusCounts[status]}"></span>`).join('')}</div><div class="status-list">${STATUS_ORDER.map(status=>`<div class="status-item"><i style="background:${statusColors[status]}"></i><span>${status[0].toUpperCase()+status.slice(1)}</span><strong>${number(summary.statusCounts[status])}</strong></div>`).join('')}</div>`;
}
function renderBreakdowns(summary){
 $('category-source-note').textContent=actualView()?'Recorded product categories · Smaller categories grouped · Freight excluded':'Synthetic item categories · Freight excluded';
 const delivered=summary.statusCounts.delivered,total=summary.totalOrders,rate=total?delivered/total:0;
 const arcLength=Math.PI*100;
 $('delivery-gauge').innerHTML=`<div class="delivery-visual"><svg viewBox="0 0 240 145" role="img" aria-label="${percent(rate)} of selected orders currently delivered"><path d="M20 125 A100 100 0 0 1 220 125" fill="none" stroke="#ffe5c7" stroke-width="22"/><path d="M20 125 A100 100 0 0 1 220 125" fill="none" stroke="#ff8800" stroke-width="22" stroke-dasharray="${rate*arcLength} ${arcLength}"/></svg><div class="delivery-value"><strong>${percent(rate)}</strong><small>Delivered orders</small></div></div><div class="delivery-caption">${number(delivered)} orders have reached delivery.</div><div class="delivery-totals"><div><small>Delivered</small><strong>${number(delivered)}</strong></div><div><small>All orders</small><strong>${number(total)}</strong></div></div>`;
 const categories=categorySegments(summary.categories);
 const palette=['#ff8800','#ffad4f','#ffc481','#ffd5a8','#ffe6ca'];
 const radius=57,circ=2*Math.PI*radius;let offset=0;
 const segments=categories.map((category,i)=>{const length=summary.gmvCents?category.gmvCents/summary.gmvCents*circ:0;const result=`<circle cx="78" cy="78" r="${radius}" fill="none" stroke="${palette[i%palette.length]}" stroke-width="13" stroke-dasharray="${Math.max(0,length-3)} ${circ-Math.max(0,length-3)}" stroke-dashoffset="${-offset}" transform="rotate(-90 78 78)"/>`;offset+=length;return result;}).join('');
 const compactGmv='R$ '+new Intl.NumberFormat('en-US',{notation:'compact',maximumFractionDigits:1}).format(summary.gmvCents/100);
 $('category-summary').innerHTML=`<div class="category-donut"><svg viewBox="0 0 156 156" role="img" aria-label="Category GMV totals ${money(summary.gmvCents)}"><circle cx="78" cy="78" r="57" fill="none" stroke="#f0ece7" stroke-width="13"/>${segments}</svg><div><small>Booked GMV</small><strong title="${money(summary.gmvCents)}">${compactGmv}</strong></div></div><div class="category-legend">${categories.map((category,i)=>`<div><i style="background:${palette[i%palette.length]}"></i><span>${escape(category.name)}</span><strong>${money(category.gmvCents)}</strong></div>`).join('')||'<p>No eligible category value in this range.</p>'}</div>`;
 $('region-summary').innerHTML=`<div class="region-total"><strong>${summary.regions.length}</strong><span>seller states represented</span></div><div class="region-list">${summary.regions.slice(0,5).map(region=>{const share=summary.gmvCents?region.gmvCents/summary.gmvCents:0;return `<div class="region-row"><div><span>${escape(region.state)}</span><strong>${percent(share)}</strong></div><div class="region-bar"><i style="width:${share*100}%"></i></div></div>`;}).join('')||'<p>No eligible item value in this range.</p>'}</div>`;
}
const qualityPanel=new QualityPanel(()=>{
 if(state.page==='quality'){
  $('export-button').disabled=qualityPanel.state==='loading'||!qualityPanel.report;
  $('announcement').textContent=qualityPanel.report?'Actual ingestion report loaded.':'Actual ingestion report is unavailable or loading.';
 }
});
function updateSource(){
 if(actualView()){
  $('source-indicator').innerHTML='<i></i>Actual PostgreSQL';$('source-indicator').classList.add('actual-pill');
  $('source-message').textContent='Actual PostgreSQL aggregates. Analyst access required; query results are read-only. Overview, sellers and cohorts use the connected database; Data Quality uses saved ingestion reports.';
  $('footer-source').textContent='Local development · Actual PostgreSQL query · No database writes';return;
 }
 const actual=state.page==='quality';
 $('source-indicator').innerHTML=actual?'<i></i>Actual run reports':'<i></i>Sample data';
 $('source-indicator').classList.toggle('actual-pill',actual);
 $('source-message').innerHTML=actual?'<strong>Actual pipeline evidence.</strong> Aggregate counts from your local ingestion reports. No raw quarantine records are exposed.':'<strong>A preview, with transparent numbers.</strong> Marketplace charts use synthetic sample data. Actual ingestion evidence is on the Data Quality page.';
 $('footer-source').innerHTML=actual?'<i></i>Local preview · Actual ingestion summaries · No database writes':'<i></i>Local preview · Synthetic marketplace data · No database writes';
}
function renderPareto(){
 const result=sellerPareto(state.summary.sellers);const rows=paretoBins(result.rows);
 $('pareto-source-pill').textContent=actualView()?'Actual PostgreSQL':'Sample data';
 if(!rows.length){$('pareto-insight').textContent='No positive eligible seller GMV in this range.';$('pareto-chart').innerHTML='';return;}
 const reached=result.rows[result.sellersToThreshold-1];
 $('pareto-insight').innerHTML=`<strong>${result.sellersToThreshold} of ${result.rows.length} sellers</strong><span>generate ${percent(reached.cumulativeShare)} of booked GMV (${percent(result.sellerFraction)} of active positive-GMV sellers).</span>`;
 const width=Math.max(720,$('pareto-chart').clientWidth),height=285,left=66,right=52,top=22,bottom=50,plotW=width-left-right,plotH=height-top-bottom;
 const highest=rows[0].gmvCents*1.15,step=plotW/rows.length,barW=Math.min(48,step*.58);
 let grid='';for(let i=0;i<=4;i++){const y=top+plotH-i/4*plotH;grid+=`<line x1="${left}" x2="${width-right}" y1="${y}" y2="${y}" class="chart-grid"/><text class="axis-label" x="${left-10}" y="${y+3}" text-anchor="end">R$ ${new Intl.NumberFormat('en-US',{notation:'compact',maximumFractionDigits:1}).format(highest*i/4/100)}</text><text class="axis-label" x="${width-right+9}" y="${y+3}">${i*25}%</text>`;}
 const points=rows.map((row,index)=>({row,x:left+step*(index+.5),y:top+plotH*(1-row.cumulativeShare)}));
 const bars=points.map(({row,x},i)=>{const h=row.gmvCents/highest*plotH;return `<g tabindex="0" role="img" aria-label="${escape(row.name)}: GMV ${money(row.gmvCents)}, cumulative ${percent(row.cumulativeShare)}"><title>${escape(row.name)}: ${money(row.gmvCents)} | Cumulative ${percent(row.cumulativeShare)}</title><rect x="${x-barW/2}" y="${top+plotH-h}" width="${barW}" height="${h}" rx="3" fill="${row.firstRank<=result.sellersToThreshold?'#ff9d29':'#ffd9ac'}"/><text class="axis-label" text-anchor="middle" x="${x}" y="${height-23}">${escape(row.label)}</text></g>`;}).join('');
 const path=points.map(({x,y},i)=>`${i?'L':'M'}${x} ${y}`).join(' '),thresholdY=top+plotH*.2;
 $('pareto-chart').innerHTML=`<svg viewBox="0 0 ${width} ${height}" role="group" aria-label="Seller Pareto chart: bars use the left BRL axis; cumulative share uses the right percentage axis">${grid}<line x1="${left}" x2="${width-right}" y1="${thresholdY}" y2="${thresholdY}" stroke="#b5a68e" stroke-dasharray="5 5"/><text class="threshold-label" x="${width-right-3}" y="${thresholdY-7}" text-anchor="end">80%</text>${bars}<path d="${path}" fill="none" stroke="#835326" stroke-width="2.2"/>${points.map(p=>`<circle cx="${p.x}" cy="${p.y}" r="3" fill="white" stroke="#835326" stroke-width="1.6"/>`).join('')}</svg>`;
}
function renderCohorts(result=buyerCohorts(state.data,state.start,state.end)){
 state.cohortSummary=result;
 $('cohort-source-pill').textContent=actualView()?'Actual PostgreSQL':'Sample identities';
 $('cohort-identity-note').textContent=actualView()?'Buyers use canonical database identities.':'Canonical buyer identities in this preview are synthetic.';
 $('cohort-history-note').textContent=actualView()?`First observed purchases use database history from ${result.meta.coverage_start||'unknown'}. Follow-up stops at the selected end date or latest available purchase, whichever is earlier. Compare cohorts with equal follow-up windows.`:'First purchase means first observed since January 2017. Repeat-rate comparisons need equal follow-up windows.';
 $('cohort-cutoff').textContent=dateLabel(result.observationEnd);
 const cards=[['Cohort buyers',number(result.buyers)],['Repeat buyers',number(result.repeatBuyers)],['Repeat-buyer rate',percent(result.repeatRate)],['Acquisition cohorts',number(result.rows.length)]];
 $('cohort-kpis').innerHTML=cards.map(([label,value])=>`<article class="kpi-card"><div class="kpi-head">${label}</div><div class="kpi-value">${value}</div><div class="kpi-bottom">${actualView()?'Actual canonical buyer history':'Synthetic canonical buyer history'}</div></article>`).join('');
 if(!result.rows.length){$('cohort-heatmap').innerHTML='<div class="no-cohorts">No first eligible purchases in this range. Returning activity alone does not create a new acquisition cohort.</div>';return;}
 $('cohort-heatmap').innerHTML=`<table class="cohort-table"><caption class="sr-only">${actualView()?'Actual':'Sample'} buyer activity by acquisition month and age, observed through ${dateLabel(result.observationEnd)}</caption><thead><tr><th scope="col">First purchase</th><th scope="col" class="number">Buyers</th>${Array.from({length:result.horizon},(_,age)=>`<th scope="col">M${age}</th>`).join('')}</tr></thead><tbody>${result.rows.map(row=>`<tr><th scope="row">${monthLabel(row.month)}</th><td class="number">${number(row.size)}</td>${row.cells.map(cell=>cell.rate===null?'<td class="unobserved"><span title="Not observed yet" aria-label="Not observed yet">—</span></td>':`<td><button class="heatmap-cell" style="background:rgba(255,136,0,${.04+cell.rate*.86});color:${cell.rate>.55?'#fff':'#754c20'}" title="${cell.count} of ${row.size} buyers · ${cell.partial?'partial month':'observed month'}" data-cohort-message="${escape(monthLabel(row.month))}, M${cell.age}: ${cell.count} of ${row.size} buyers (${percent(cell.rate)})${cell.partial?' — partial month':''}" aria-label="${escape(monthLabel(row.month))}, month ${cell.age}: ${cell.count} of ${row.size} buyers, ${percent(cell.rate)}${cell.partial?', partial month':''}">${percent(cell.rate)}${cell.partial?'*':''}</button></td>`).join('')}</tr>`).join('')}</tbody></table>`;
 $('cohort-heatmap').querySelectorAll('[data-cohort-message]').forEach(button=>button.addEventListener('click',()=>toast(button.dataset.cohortMessage)));
}
function render(){
 if(actualView()){renderActual();return;}
 $('analytics-status').textContent=live.enabled?'Actual connection enabled for Overview, sellers and cohorts. Data Quality uses saved reports.':'Sample mode. Enter an analyst token to query PostgreSQL Overview, sellers and cohorts. Tokens stay in tab memory only.';
 $('loading-state').querySelector('p').textContent='Preparing your sample workspace…';
 if(state.page==='quality'){
  updateSource();$('filter-summary').textContent='Actual ingestion run';$('range-label').textContent='Run-level report';
  $('date-toggle').disabled=true;$('date-toggle').title='Ingestion summaries use run-level scope.';
  $('dashboard-content').hidden=false;$('loading-state').hidden=true;$('error-state').hidden=true;$('empty-state').hidden=true;
  document.querySelectorAll('.dashboard-page').forEach(page=>page.hidden=page.id!=='quality-page');
  $('export-button').disabled=qualityPanel.state==='loading'||!qualityPanel.report;qualityPanel.ensureLoaded();return;
 }
 if(!state.data){
  updateSource();$('dashboard-content').hidden=true;$('export-button').disabled=true;$('date-toggle').disabled=true;
  $('loading-state').hidden=!state.busy;$('error-state').hidden=state.busy;
  $('load-error').textContent='Sample charts are unavailable. Retry loading the local fixture.';return;
 }
 const summary=aggregate(state.data,state.start,state.end);state.summary=summary;
 $('range-label').textContent=`${dateLabel(state.start)} – ${dateLabel(state.end)}`;
 $('filter-summary').textContent=state.page==='quality'?'Actual ingestion run':state.page==='cohorts'?'First-purchase cohort window':'Marketplace performance';
 updateSource();$('export-button').disabled=state.page==='quality'?(qualityPanel.state==='loading'||!qualityPanel.report):false;
 $('date-toggle').disabled=state.page==='quality';$('date-toggle').title=state.page==='quality'?'Ingestion summaries use run-level scope.':'';
 $('dashboard-content').hidden=false;$('loading-state').hidden=true;$('error-state').hidden=true;
 const empty=summary.totalOrders===0&&!['quality','cohorts'].includes(state.page);$('empty-state').hidden=!empty;
 document.querySelectorAll('.dashboard-page').forEach(page=>page.hidden=empty||page.id!==state.page+'-page');
 if(!empty){renderKpis(summary);$('top-sellers-table').innerHTML=sellerTable(summary.sellers.slice(0,5));renderStatuses(summary);renderBreakdowns(summary);renderSellers();if(state.page==='overview')renderChart();if(state.page==='sellers')renderPareto();if(state.page==='cohorts')renderCohorts();if(state.page==='quality')qualityPanel.ensureLoaded();}
 announce(`${summary.totalOrders} sample orders selected from ${dateLabel(state.start)} through ${dateLabel(state.end)}.`);
}
function navigate(){
 $('date-panel').hidden=true;$('date-toggle').setAttribute('aria-expanded','false');
 state.page=Object.hasOwn(pageInfo,location.hash.slice(1))?location.hash.slice(1):'overview';
 const [label,title,description]=pageInfo[state.page];$('breadcrumb-page').textContent=label;$('page-title').innerHTML=escape(title)+'<span class="title-dot">.</span>';$('page-subtitle').textContent=description;document.title=label+' · OLISTCORE Analytics';
 document.querySelectorAll('[data-page]').forEach(link=>{const active=link.dataset.page===state.page;link.classList.toggle('active',active);if(active)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current');});
 render();
}
function renderActual(){
 updateSource();$('range-label').textContent=`${dateLabel(state.start)} – ${dateLabel(state.end)}`;
 $('filter-summary').textContent=state.page==='cohorts'?'First-observed purchase window':state.page==='overview'?'Actual marketplace purchase window':'Actual seller purchase window';
 $('date-toggle').disabled=false;
 const payload=live.read(state.page,state.start,state.end);
 $('dashboard-content').hidden=!payload;$('loading-state').hidden=!!payload||!!live.failure;
 $('loading-state').querySelector('p').textContent='Querying actual PostgreSQL aggregates…';
 $('error-state').hidden=!live.failure;$('empty-state').hidden=true;$('export-button').disabled=!payload;
 $('load-error').textContent=live.failure?.message||'';
 $('analytics-status').textContent=live.failure?.message||(payload?`Actual PostgreSQL · queried ${payload.meta.queried_at} · coverage ${payload.meta.coverage_start||'empty'} through ${payload.meta.coverage_end||'empty'}. Refresh to query again.`:'Loading actual PostgreSQL results. No sample fallback is used.');
 if(!payload){state.summary=null;state.cohortSummary=null;return;}
 document.querySelectorAll('.dashboard-page').forEach(page=>page.hidden=page.id!==state.page+'-page');
 if(state.page==='overview'){
  state.summary=payload;renderKpis(payload);renderChart();
  $('top-sellers-table').innerHTML=sellerTable(payload.sellers.slice(0,5));renderStatuses(payload);renderBreakdowns(payload);
 }else if(state.page==='sellers'){state.summary=payload;renderSellers();renderPareto();}else{state.summary=null;renderCohorts(payload);}
 announce('Actual PostgreSQL aggregates loaded.');
}
async function load(){
 if(state.busy)return;state.busy=true;if(state.page!=='quality'&&!actualView()){$('loading-state').hidden=false;$('error-state').hidden=true;$('empty-state').hidden=true;$('dashboard-content').hidden=true;$('export-button').disabled=true;$('date-toggle').disabled=true;}
 loadController=new AbortController();const timeout=setTimeout(()=>loadController.abort(),10000);
 try{const response=await fetch('./fixtures/sample-orders.json',{signal:loadController.signal,cache:'no-store'});if(!response.ok)throw new Error('The sample dataset could not be retrieved.');state.data=validateDataset(await response.json());render();}
 catch(error){if(state.page==='quality'||actualView()){announce('Sample charts are unavailable; actual sources remain separate.');return;}$('loading-state').hidden=true;$('error-state').hidden=false;$('load-error').textContent=error.name==='AbortError'?'Loading took too long. Check the local server and try again.':error.message;announce('Sample data could not be loaded.');}
 finally{clearTimeout(timeout);state.busy=false;}
}
$('date-toggle').addEventListener('click',()=>datePanel($('date-panel').hidden));$('date-cancel').addEventListener('click',()=>datePanel(false));
$('date-panel').addEventListener('submit',event=>{event.preventDefault();const start=$('date-start').value,end=$('date-end').value;try{validateRange(start,end);if(!actualView())aggregate(state.data,start,end);state.start=start;state.end=end;datePanel(false);render();}catch(error){$('date-error').textContent=error.message;}});
document.querySelectorAll('[data-preset]').forEach(button=>button.addEventListener('click',()=>{const preset=button.dataset.preset;$('date-start').value=preset==='all'?state.data.meta.start:preset==='last6'?'2018-03-01':'2018-01-01';$('date-end').value=actualView()?'2018-08-31':state.data.meta.end;$('date-error').textContent='';}));
document.addEventListener('click',event=>{if(!$('date-panel').hidden&&!event.target.closest('.date-control')){$('date-panel').hidden=true;$('date-toggle').setAttribute('aria-expanded','false');}});
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&!$('date-panel').hidden)datePanel(false);});
document.querySelectorAll('[data-chart]').forEach(button=>button.addEventListener('click',()=>{state.chart=button.dataset.chart;renderChart();}));
$('seller-search').addEventListener('input',event=>{state.search=event.target.value;$('global-seller-search').value=event.target.value;renderSellers();});
$('global-seller-search').addEventListener('keydown',event=>{if(event.key==='Enter'&&(state.data||actualView())){event.preventDefault();state.search=event.target.value.trim();$('seller-search').value=state.search;if(state.page==='sellers'&&state.summary)renderSellers();else location.hash='sellers';}});
$('reset-range').addEventListener('click',()=>{state.start=state.data.meta.start;state.end=state.data.meta.end;render();});
$('retry-button').addEventListener('click',()=>{if(actualView()){live.failure=null;live.cache.clear();render();}else load();});
document.querySelectorAll('[data-open-definitions]').forEach(button=>button.addEventListener('click',()=>$('definitions-dialog').showModal()));
$('close-definitions').addEventListener('click',()=>$('definitions-dialog').close());
$('definitions-dialog').addEventListener('click',event=>{if(event.target===$('definitions-dialog')){const rect=event.target.getBoundingClientRect();if(event.clientX<rect.left||event.clientX>rect.right||event.clientY<rect.top||event.clientY>rect.bottom)event.target.close();}});
$('export-button').addEventListener('click',()=>{
 if(state.page==='quality'&&!qualityPanel.report)return;
 if(state.page==='cohorts'&&!state.cohortSummary)return;
 if(!['quality','cohorts'].includes(state.page)&&!state.summary)return;
 let csv=state.page==='quality'?qualityCsv(qualityPanel.report):state.page==='overview'?monthlyCsv(state.summary,actualView()?'postgresql':'sample'):'';
 if(state.page==='sellers')csv=['data_mode,seller,state,eligible_orders,gmv_brl,allocated_freight_brl',...state.summary.sellers.filter(s=>(s.name+' '+s.state).toLowerCase().includes(state.search.toLowerCase())).map(s=>`${actualView()?'postgresql':'sample'},${s.name},${s.state},${s.orderCount},${(s.gmvCents/100).toFixed(2)},${(s.freightCents/100).toFixed(2)}`)].join('\r\n');
 if(state.page==='quality')csv=qualityCsv(qualityPanel.report);
 if(state.page==='cohorts')csv=['data_mode,cohort,buyers,month_age,active_buyers,rate,observed,partial',...state.cohortSummary.rows.flatMap(row=>row.cells.map(cell=>`${actualView()?'postgresql':'sample'},${row.month},${row.size},${cell.age},${cell.count??''},${cell.rate??''},${cell.rate!==null},${cell.partial}`))].join('\r\n');
 const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));const link=document.createElement('a');link.href=url;link.download=state.page==='quality'?`olistcore-actual-quality-${qualityPanel.report.run_id}.csv`:`olistcore-${actualView()?'postgresql':'sample'}-${state.page}-${state.start}_${state.end}.csv`;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);toast(state.page==='quality'?'Actual ingestion event counts exported. Raw records were excluded.':actualView()?'Actual PostgreSQL aggregates exported.':'Sample data exported. This is not a live database report.');
});
window.addEventListener('hashchange',navigate);window.addEventListener('resize',()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(()=>{if(state.page==='overview'&&state.summary&&!$('overview-page').hidden)renderChart();if(state.page==='sellers'&&state.summary)renderPareto();},120);});
navigate();load();
