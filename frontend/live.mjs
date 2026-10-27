/** Analyst token stays in memory for this tab; never in URLs or browser storage. */
export class LiveInsights {
  constructor(onChange,onConnect){
    this.enabled=false;this.token='';this.cache=new Map();this.pending=null;this.failure=null;
    this.onChange=onChange;
    document.getElementById('analytics-connect').addEventListener('submit',event=>{
      event.preventDefault();const input=document.getElementById('analyst-token');
      this.cancel();this.cache.clear();this.token=input.value.trim();input.value='';this.enabled=true;this.failure=null;
      onConnect();onChange();
    });
    document.getElementById('analytics-sample').addEventListener('click',()=>{
      this.cancel();this.enabled=false;this.token='';this.cache.clear();this.failure=null;onChange();
    });
    document.getElementById('analytics-refresh').addEventListener('click',()=>{
      this.cancel();this.cache.clear();this.failure=null;onChange();
    });
  }
  cancel(){this.pending?.controller.abort();this.pending=null;}
  read(page,start,end){
    const key=`${page}:${start}:${end}`;
    if(this.cache.has(key))return this.cache.get(key);
    if(this.pending?.key===key||this.failure?.key===key)return null;
    this.cancel();this.failure=null;
    const controller=new AbortController();this.pending={key,controller};
    this.fetch(page,start,end,key,controller);return null;
  }
  async fetch(page,start,end,key,controller){
    const timer=setTimeout(()=>controller.abort(),15000);
    try{
      const response=await fetch(`/api/analytics/${page}?`+new URLSearchParams({start,end}),{
        headers:{Authorization:'Bearer '+this.token},cache:'no-store',credentials:'omit',signal:controller.signal});
      if(!response.ok){
        const messages={401:'Analyst token expired or invalid. Generate a new local analyst token and reconnect.',403:'Analyst access is required. Buyer tokens cannot read marketplace analytics.',422:'Invalid date range or observation cutoff.'};
        throw new Error(messages[response.status]||'Analytics unavailable. Start or restart the FastAPI server, then refresh.');
      }
      const data=validateLivePayload(await response.json(),page,start,end);
      if(this.pending?.controller===controller){this.cache.set(key,data);if(this.cache.size>10)this.cache.delete(this.cache.keys().next().value);}
    }catch(error){
      if(this.pending?.controller===controller)this.failure={key,message:error.name==='AbortError'?'Analytics request timed out. Refresh to retry.':error.message};
    }finally{
      clearTimeout(timer);
      if(this.pending?.controller===controller){this.pending=null;this.onChange();}
    }
  }
}

export function validateLivePayload(data,page,start,end){
  if(data?.meta?.source!=='postgresql'||data.start!==start||data.end!==end||!data.meta.queried_at)
    throw new Error('Analytics source or filter does not match the request. No sample fallback was used.');
  const count=n=>Number.isSafeInteger(n)&&n>=0;
  if(page==='sellers'){
    if(!Array.isArray(data.sellers)||!count(data.gmvCents)||data.sellers.some(s=>!count(s.gmvCents)||!count(s.freightCents)||!count(s.orderCount)||typeof s.id!=='string'||typeof s.name!=='string'||typeof s.state!=='string')||data.sellers.reduce((n,s)=>n+s.gmvCents,0)!==data.gmvCents)
      throw new Error('Seller totals failed reconciliation.');
  }else if(!Array.isArray(data.rows)||!count(data.buyers)||!count(data.repeatBuyers)||data.repeatBuyers>data.buyers||data.rows.reduce((n,r)=>n+r.size,0)!==data.buyers){
    throw new Error('Cohort counts failed reconciliation.');
  }
  return data;
}
