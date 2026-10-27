/** Actual local ingestion report UI. Aggregate counts only; raw records never enter the browser. */
const $=id=>document.getElementById(id);
const number=value=>new Intl.NumberFormat('en-US').format(value);
const escape=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const statusLabel=status=>({loaded:'Loaded',validated:'Dry-run validated',prepared:'Prepared only',database_failed:'Database failed'}[status]||'Unknown');
export class QualityPanel {
  constructor(onStatus){
    this.onStatus=onStatus;this.state='idle';this.runs=[];this.report=null;
    $('quality-refresh').addEventListener('click',()=>this.load());
    $('quality-run').addEventListener('change',event=>this.choose(event.target.value));
  }
  ensureLoaded(){if(this.state==='idle')this.load();}
  async load(){
    if(this.state==='loading')return;
    this.state='loading';this.onStatus();
    $('quality-loading').hidden=false;$('quality-error').hidden=true;$('quality-report').hidden=true;
    $('quality-run').disabled=true;$('quality-refresh').disabled=true;
    const controller=new AbortController();const timeout=setTimeout(()=>controller.abort(),15000);
    try{
      const response=await fetch('/api/quality/runs',{cache:'no-store',credentials:'omit',signal:controller.signal});
      if(!response.ok)throw new Error('The local report endpoint is unavailable. Restart scripts/serve_dashboard.py to load the updated server.');
      const payload=await response.json();
      if(payload.source!=='actual_local_ingestion_reports'||!Array.isArray(payload.runs))throw new Error('The quality endpoint returned an unexpected response.');
      this.runs=payload.runs;this.state='ready';
      $('quality-run').innerHTML=this.runs.map(run=>`<option value="${escape(run.run_id)}">${escape(statusLabel(run.status))} · ${escape(new Date(run.report_modified_at).toLocaleString('en-GB',{timeZone:'UTC'}))} UTC · ${escape(run.run_id.slice(0,8))}</option>`).join('');
      if(!this.runs.length){
        this.report=null;$('quality-run').innerHTML='<option>No valid local reports</option>';
        $('quality-error').textContent='No valid ingestion reports were found. Run olist_cleaner.py --dry-run to create a validation report, or complete an actual load. No sample counts are substituted.';
        $('quality-error').hidden=false;
      }else{
        const selected=this.runs.find(run=>run.run_id===this.report?.run_id)||this.runs.find(run=>run.status==='loaded')||this.runs[0];
        this.choose(selected.run_id);$('quality-run').disabled=false;
      }
      if(payload.skipped_reports){$('quality-error').textContent=`${payload.skipped_reports} unreadable or invalid report(s) were skipped. The selected report below is actual data.`;$('quality-error').hidden=false;}
    }catch(error){
      this.state='error';this.report=null;
      $('quality-error').textContent=error.name==='AbortError'?'Report loading timed out. Retry or inspect the local ingestion reports.':error.message;
      $('quality-error').hidden=false;
    }finally{
      clearTimeout(timeout);$('quality-loading').hidden=true;$('quality-refresh').disabled=false;this.onStatus();
    }
  }
  choose(runId){
    this.report=this.runs.find(run=>run.run_id===runId)||null;
    if(!this.report)return;
    $('quality-run').value=runId;this.render();this.onStatus();
  }
  render(){
    const q=this.report;if(!q)return;
    const source=q.source_counts.orders,accepted=q.accepted_counts.orders;
    const cards=[['Source orders',number(source)],['Accepted orders',number(accepted)],['Excluded orders',number(q.excluded_orders)],['Acceptance rate',q.acceptance_rate===null?'—':(q.acceptance_rate*100).toFixed(2)+'%']];
    $('quality-kpis').innerHTML=cards.map(([label,value])=>`<article class="kpi-card"><div class="kpi-head">${label}</div><div class="kpi-value">${value}</div><div class="kpi-bottom">Actual selected ingestion report</div></article>`).join('');
    const timestamp=new Date(q.report_modified_at).toLocaleString('en-GB',{timeZone:'UTC'});
    $('quality-provenance').innerHTML=`<div><span class="run-status ${q.status==='loaded'?'loaded':'not-loaded'}">${escape(statusLabel(q.status))}</span><code>${escape(q.run_id)}</code></div><p>Report modified ${escape(timestamp)} UTC. ${q.status==='loaded'?'The saved report records a successful database load.':'This run does not demonstrate a successful database load.'}</p>${q.warnings.map(w=>`<p class="report-warning">${escape(w)}</p>`).join('')}`;
    let reasons=q.reasons.filter(r=>r.severity==='rejected');let label='Rejection events by reason';
    if(!reasons.length&&q.reasons.some(r=>r.severity==='unspecified')){reasons=q.reasons;label='Recorded events (mixed severity)';}
    const total=reasons.reduce((sum,r)=>sum+r.count,0);
    reasons=[...reasons].sort((a,b)=>b.count-a.count||a.reason.localeCompare(b.reason));
    $('quality-reasons-title').textContent=label;
    $('quality-reasons-note').textContent=`${number(total)} displayed events. One order and its children can produce several events.`;
    $('quality-reasons').innerHTML=reasons.map(r=>`<div class="reason"><div class="reason-label"><span>${escape(r.reason.replaceAll('_',' '))}</span><strong>${number(r.count)} events</strong></div><div class="reason-track"><i style="width:${total?r.count/total*100:0}%"></i></div></div>`).join('')||'<p class="chart-note">No rejection events recorded for this report.</p>';
    const entities=['users','sellers','products','orders','order_items','order_payments'];
    $('quality-entities').innerHTML=`<table><caption class="sr-only">Actual accepted input and inserted row counts for the selected run</caption><thead><tr><th scope="col">Entity</th><th scope="col" class="number">Accepted</th><th scope="col" class="number">Inserted</th></tr></thead><tbody>${entities.map(entity=>`<tr><td>${entity}</td><td class="number">${q.accepted_counts[entity]===undefined?'—':number(q.accepted_counts[entity])}</td><td class="number">${q.inserted_counts[entity]===undefined?'—':number(q.inserted_counts[entity])}</td></tr>`).join('')}</tbody></table>`;
    $('quality-event-summary').innerHTML=`<div><strong>${number(q.event_counts.rejected||0)}</strong><span>Rejection events</span></div><div><strong>${number(q.event_counts.normalized||0)}</strong><span>Normalization events</span></div>`;
    $('quality-report').hidden=false;
  }
}
