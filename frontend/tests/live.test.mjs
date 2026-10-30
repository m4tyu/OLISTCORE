import test from 'node:test';
import assert from 'node:assert/strict';
import {validateLivePayload} from '../live.mjs';
import {sellerPareto,paretoBins,monthlyCsv,categorySegments} from '../analytics.mjs';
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

const overview={...base,totalOrders:3,eligibleOrders:1,freightCents:2,aovCents:100,cancellationRate:1/3,
 statusCounts:{delivered:1,shipped:0,processing:0,approved:0,created:0,invoiced:0,canceled:1,unavailable:1},
 months:[{month:'2018-01',orderCount:1,gmvCents:100}],categories:[{name:'books',gmvCents:100}],regions:[{state:'SP',gmvCents:100}],previous:null};
test('Actual Overview reconciles each allocation and keeps canceled/unavailable out of eligible counts',()=>{
 assert.equal(validateLivePayload(overview,'overview',base.start,base.end),overview);
 for(const change of [{totalOrders:4},{eligibleOrders:2},{freightCents:3},{months:[{month:'2018-01',orderCount:2,gmvCents:100}]},{categories:[{name:'books',gmvCents:99}]},{regions:[]},{aovCents:101},{cancellationRate:0}]){
  assert.throws(()=>validateLivePayload({...overview,...change},'overview',base.start,base.end));
 }
});
test('Actual monthly CSV identifies PostgreSQL, keeps cents exact and leaves empty AOV blank',()=>{
 const csv=monthlyCsv({months:[{month:'2018-01',orderCount:2,gmvCents:1010},{month:'2018-02',orderCount:0,gmvCents:0}]},'postgresql');
 assert.match(csv,/postgresql,2018-01,2,10.10,5.05/);
 assert.match(csv,/postgresql,2018-02,0,0.00,/);
 assert.doesNotMatch(csv,/sample/);
});
test('Actual category donut includes all value in a clearly labeled remainder',()=>{
 const source=Array.from({length:75},(_,i)=>({name:'Category '+i,gmvCents:75-i}));
 const grouped=categorySegments(source);
 assert.equal(grouped.length,5);assert.equal(grouped.at(-1).name,'Other categories (grouped)');
 assert.equal(grouped.reduce((n,r)=>n+r.gmvCents,0),source.reduce((n,r)=>n+r.gmvCents,0));
 assert.equal(categorySegments(source.slice(0,5)).length,5);
});
