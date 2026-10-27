import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { aggregate, comparison, previousRange, validateRange, validateDataset, monthlyCsv, sellerPareto, buyerCohorts, qualityCsv } from '../analytics.mjs';
const sellers=[{id:'a',name:'Seller A',state:'SP'},{id:'b',name:'Seller B',state:'RJ'}];
const item=(sellerId,priceCents,freightCents=50)=>({sellerId,priceCents,freightCents});
const order=(id,status,items,purchaseDate='2018-01-10')=>({id,status,items,purchaseDate});
const fixture={meta:{mode:'sample',start:'2017-01-01',end:'2018-08-31'},sellers,quality:{},orders:[
 order('1','delivered',[item('a',1000),item('a',500),item('b',250)]),
 order('2','canceled',[item('a',9999)]),order('3','unavailable',[item('b',8888)]),
 order('4','created',[item('b',10),item('b',20)],'2018-02-01')
]};

test('GMV excludes freight and canceled/unavailable orders, with exact integer money',()=>{
 const s=aggregate(fixture,'2018-01-01','2018-02-28');
 assert.equal(s.gmvCents,1780);assert.equal(s.freightCents,250);assert.equal(s.eligibleOrders,2);assert.equal(s.aovCents,890);
});
test('Multi-item orders are counted once per seller and multi-seller money is allocated once',()=>{
 const s=aggregate(fixture,'2018-01-01','2018-02-28');
 assert.deepEqual(s.sellers.map(s=>[s.id,s.orderCount,s.gmvCents]),[['a',1,1500],['b',2,280]]);
 assert.equal(s.sellers.reduce((n,s)=>n+s.gmvCents,0),s.gmvCents);
});
test('Cancellation denominator includes all selected order statuses',()=>{
 const s=aggregate(fixture,'2018-01-01','2018-02-28');assert.equal(s.totalOrders,4);assert.equal(s.cancellationRate,.25);
 assert.equal(Object.values(s.statusCounts).reduce((a,b)=>a+b,0),4);
});
test('UTC purchase dates are inclusive and all monthly buckets are present',()=>{
 const s=aggregate(fixture,'2018-01-10','2018-03-01');assert.equal(s.totalOrders,4);
 assert.deepEqual(s.months.map(m=>[m.month,m.gmvCents]),[['2018-01',1750],['2018-02',30],['2018-03',0]]);
 assert.equal(aggregate(fixture,'2018-01-11','2018-01-31').totalOrders,0);
});
test('Empty selection has null ratios and finite zero totals',()=>{
 const s=aggregate(fixture,'2020-01-01','2020-01-31');assert.equal(s.gmvCents,0);assert.equal(s.aovCents,null);assert.equal(s.cancellationRate,null);assert.deepEqual(s.sellers,[]);
});
test('Canceled-only selection is not falsely treated as missing data',()=>{
 const d={...fixture,orders:[fixture.orders[1]]};const s=aggregate(d,'2018-01-01','2018-01-31');
 assert.equal(s.totalOrders,1);assert.equal(s.eligibleOrders,0);assert.equal(s.aovCents,null);assert.equal(s.cancellationRate,1);
});
for(const [start,end] of [['2018-02-30','2018-03-01'],['2018-01-02','2018-01-01'],['bad','2018-01-01']]) {
 test(`Reject invalid/reversed range ${start}`,()=>assert.throws(()=>validateRange(start,end)));
}
test('Reject excessively wide month ranges',()=>assert.throws(()=>aggregate(fixture,'2000-01-01','2020-01-01'),/10 years/));
test('Comparison uses an equal-length preceding period and requires full coverage',()=>{
 assert.deepEqual(previousRange('2018-01-01','2018-01-31'),{start:'2017-12-01',end:'2017-12-31'});
 assert.equal(comparison(fixture,'2017-01-01','2017-01-31'),null);
 assert.ok(comparison(fixture,'2018-01-01','2018-01-31'));
});
test('Exports identify sample mode and keep empty AOV blank',()=>{
 const csv=monthlyCsv(aggregate(fixture,'2018-01-01','2018-03-31'));
 assert.match(csv,/data_mode,month,eligible_orders,gmv_brl/);assert.match(csv,/sample,2018-01,1,17.50,17.50/);assert.match(csv,/sample,2018-03,0,0.00,/);
});
test('Dataset validation rejects duplicate order IDs, unknown sellers and noninteger money',()=>{
 assert.throws(()=>validateDataset({...fixture,orders:[fixture.orders[0],fixture.orders[0]]}));
 assert.throws(()=>validateDataset({...fixture,orders:[order('new','delivered',[item('missing',1)])]}));
 assert.throws(()=>validateDataset({...fixture,orders:[order('new','delivered',[item('a',1.1)])]}));
});
test('Full sample fixture has consistent financial, status, month and seller totals',()=>{
 const d=validateDataset(JSON.parse(readFileSync(new URL('../fixtures/sample-orders.json',import.meta.url),'utf8')));
 const s=aggregate(d,d.meta.start,d.meta.end);
 assert.equal(s.totalOrders,3600);assert.equal(d.sellers.length,12);
 assert.equal(s.months.reduce((n,m)=>n+m.gmvCents,0),s.gmvCents);
 assert.equal(s.months.reduce((n,m)=>n+m.orderCount,0),s.eligibleOrders);
 assert.equal(s.sellers.reduce((n,m)=>n+m.gmvCents,0),s.gmvCents);
 assert.ok(d.orders.every(order=>order.buyerId.startsWith("sample-buyer-")));
 assert.equal(d.meta.observationEnd,"2018-08-31");
});


test('Category and seller-state values allocate item GMV once without changing marketplace totals',()=>{
 const d={...fixture,orders:[order('x','delivered',[{...item('a',100),category:'Electronics'},{...item('a',50),category:'Home'},{...item('b',25),category:'Electronics'}]),order('y','canceled',[{...item('a',999),category:'Electronics'}])]};
 const s=aggregate(d,'2018-01-01','2018-01-31');
 assert.deepEqual(s.categories,[{name:'Electronics',gmvCents:125},{name:'Home',gmvCents:50}]);
 assert.deepEqual(s.regions,[{state:'SP',gmvCents:150},{state:'RJ',gmvCents:25}]);
 assert.equal(s.categories.reduce((sum,c)=>sum+c.gmvCents,0),s.gmvCents);
 assert.equal(s.regions.reduce((sum,c)=>sum+c.gmvCents,0),s.gmvCents);
});

test('Existing items without category keep an explicit Uncategorized bucket',()=>{
 const s=aggregate(fixture,'2018-01-01','2018-02-28');
 assert.deepEqual(s.categories,[{name:'Uncategorized',gmvCents:1780}]);
});


test('Category contract rejects non-text classifications before rendering',()=>{
 assert.throws(()=>validateDataset({...fixture,orders:[order('bad','delivered',[{...item('a',100),category:42}])]}),/category/);
});


test('Pareto finds the measured minimum reaching 80%, not an assumed 20% seller count',()=>{
 const source=[{id:'c',name:'C',gmvCents:15},{id:'a',name:'A',gmvCents:60},{id:'z',name:'Zero',gmvCents:0},{id:'b',name:'B',gmvCents:25}];
 const result=sellerPareto(source);
 assert.deepEqual(result.rows.map(r=>r.id),['a','b','c']);assert.equal(result.sellersToThreshold,2);
 assert.equal(result.rows[1].cumulativeShare,.85);assert.equal(result.rows.at(-1).cumulativeShare,1);
 assert.equal(source[0].id,'c');
});
test('Pareto exact threshold, deterministic ties and no positive GMV',()=>{
 assert.equal(sellerPareto([{id:'b',gmvCents:20},{id:'a',gmvCents:80}]).sellersToThreshold,1);
 assert.deepEqual(sellerPareto([{id:'b',gmvCents:50},{id:'a',gmvCents:50}]).rows.map(r=>r.id),['a','b']);
 assert.equal(sellerPareto([{id:'x',gmvCents:0}]).sellersToThreshold,0);
 assert.throws(()=>sellerPareto([],0));
});
const cohortOrder=(id,buyerId,date,status='delivered')=>({...order(id,status,[item('a',100)],date),buyerId});
const cohortData={...fixture,meta:{...fixture.meta,end:'2018-03-31',observationEnd:'2018-02-28'},orders:[
 cohortOrder('old','A','2017-12-01'),cohortOrder('return','A','2018-01-05'),
 cohortOrder('canceled','B','2018-01-01','canceled'),cohortOrder('firstB','B','2018-01-10'),cohortOrder('againB','B','2018-01-20'),
 cohortOrder('febB1','B','2018-02-01'),cohortOrder('febB2','B','2018-02-15'),
 cohortOrder('firstC','C','2018-01-15'),cohortOrder('firstD','D','2018-02-02'),cohortOrder('marchD','D','2018-03-01')
]};
test('Cohorts resolve first eligible purchase before acquisition filtering',()=>{
 const result=buyerCohorts(cohortData,'2018-01-01','2018-02-28');
 assert.equal(result.buyers,3);assert.equal(result.repeatBuyers,1);
 assert.deepEqual(result.rows.map(r=>[r.month,r.size]),[['2018-01',2],['2018-02',1]]);
});
test('Cohorts deduplicate activity, keep observed zero and mask future periods',()=>{
 const result=buyerCohorts(cohortData,'2018-01-01','2018-02-28');
 assert.equal(result.rows[0].cells[0].count,2);assert.equal(result.rows[0].cells[0].rate,1);
 assert.equal(result.rows[0].cells[1].count,1);assert.equal(result.rows[0].cells[1].rate,.5);
 assert.equal(result.rows[0].cells[2].rate,null);assert.equal(result.rows[1].cells[1].rate,null);
 const noRepeat=buyerCohorts({...cohortData,orders:[cohortOrder('single','Q','2018-01-01')]},'2018-01-01','2018-01-31');
 assert.equal(noRepeat.rows[0].cells[1].rate,0);assert.equal(noRepeat.rows[0].cells[2].rate,null);
});
test('Partial observation months are marked and activity after cutoff is excluded',()=>{
 const result=buyerCohorts({...cohortData,meta:{...cohortData.meta,observationEnd:'2018-03-15'}},'2018-02-01','2018-02-28');
 assert.equal(result.repeatBuyers,1);assert.equal(result.rows[0].cells[1].rate,1);assert.equal(result.rows[0].cells[1].partial,true);
 assert.equal(result.rows[0].cells[2].rate,null);
});
test('Cohort acquisition can be empty even when selected months contain returning orders',()=>{
 const result=buyerCohorts({...cohortData,orders:cohortData.orders.filter(o=>o.buyerId==='A')},'2018-01-01','2018-01-31');
 assert.equal(result.buyers,0);assert.equal(result.repeatRate,null);assert.deepEqual(result.rows,[]);
});
test('Cohorts require canonical identities rather than treating checkout IDs as buyers',()=>{
 assert.throws(()=>buyerCohorts(fixture,'2018-01-01','2018-02-28'),/Canonical/);
});
test('Quality export labels actual source, severity and run ID without raw records or formula execution',()=>{
 const csv=qualityCsv({run_id:'example-run',status:'loaded',reasons:[{reason:'=BAD(),quoted',severity:'rejected',count:3}]});
 assert.match(csv,/actual_local_ingestion_report,example-run,loaded/);assert.match(csv,/"'=BAD\(\),quoted"/);
 assert.match(csv,/,rejected,3/);assert.doesNotMatch(csv,/record/);
});
