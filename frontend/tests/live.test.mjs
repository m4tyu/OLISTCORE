import test from 'node:test';
import assert from 'node:assert/strict';
import {validateLivePayload} from '../live.mjs';
import {sellerPareto,paretoBins} from '../analytics.mjs';
const meta={source:'postgresql',queried_at:'2026-10-28T00:00:00Z'};
const base={meta,start:'2018-01-01',end:'2018-08-31',gmvCents:100,sellers:[{id:'a',name:'Seller a',state:'SP',gmvCents:100,freightCents:2,orderCount:1}]};
test('Live payload rejects fake provenance, stale filters and nonreconciled money',()=>{
 assert.equal(validateLivePayload(base,'sellers',base.start,base.end),base);
 assert.throws(()=>validateLivePayload({...base,meta:{source:'sample'}},'sellers',base.start,base.end));
 assert.throws(()=>validateLivePayload(base,'sellers','2017-01-01',base.end));
 assert.throws(()=>validateLivePayload({...base,gmvCents:99},'sellers',base.start,base.end));
 assert.throws(()=>validateLivePayload({...base,gmvCents:NaN},'sellers',base.start,base.end));
});
test('Large Pareto plots keep every seller GMV and final cumulative share',()=>{
 const result=sellerPareto(Array.from({length:3095},(_,i)=>({id:String(i),name:'Seller '+i,gmvCents:3095-i})));
 const bins=paretoBins(result.rows);
 assert.ok(bins.length<=30);
 assert.equal(bins.reduce((n,r)=>n+r.gmvCents,0),result.totalGmvCents);
 assert.equal(bins.at(-1).cumulativeShare,1);
 assert.equal(bins[0].firstRank,1);assert.equal(bins.at(-1).rank,3095);
});
test('Live cohort aggregate sizes and repeat totals must reconcile',()=>{
 const data={meta,start:base.start,end:base.end,rows:[{size:2}],buyers:2,repeatBuyers:1};
 assert.equal(validateLivePayload(data,'cohorts',base.start,base.end),data);
 assert.throws(()=>validateLivePayload({...data,buyers:3},'cohorts',base.start,base.end));
 assert.throws(()=>validateLivePayload({...data,repeatBuyers:3},'cohorts',base.start,base.end));
});
