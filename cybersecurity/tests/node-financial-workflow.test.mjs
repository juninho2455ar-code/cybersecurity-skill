import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Worker } from 'node:worker_threads';
import { Ledger, ProviderStub, WorkflowError, SimulatedInterruption, processMessage } from '../examples/node-financial-workflow.mjs';

const A={tenant:'tenant-a',active:true,role:'finance'};
const B={tenant:'tenant-b',active:true,role:'finance'};
const request=(operation='op-1',amount=400,destination='destination-demo') => ({operation,amount,destination,currency:'BRL'});
function setup(t){
  const dir=mkdtempSync(join(tmpdir(),'synthetic-node-fin-'));
  const ledgerPath=join(dir,'ledger.sqlite'),providerPath=join(dir,'provider.sqlite');
  const ledger=Ledger.initialize(ledgerPath),provider=ProviderStub.initialize(providerPath);
  ledger.seedTenant('tenant-a',1000);
  ledger.seedTenant('tenant-b',1000);
  t.after(()=>{ledger.close();provider.close();rmSync(dir,{recursive:true,force:true});});
  return {ledger,provider,ledgerPath,providerPath};
}
function invariant(ledger,tenant,expected){
  const s=ledger.snapshot(tenant);
  assert.deepEqual(s.balances,expected);
  assert.ok(s.balances.available>=0&&s.balances.reserved>=0);
  assert.equal(Object.values(s.balances).reduce((a,b)=>a+b,0),0);
  for(const batch of s.batches) { assert.equal(batch.legs,2);assert.equal(batch.total,0); }
  return s;
}
const start={available:1000,reserved:0,provider_cleared:0,opening_equity:-1000};
const reserved={available:600,reserved:400,provider_cleared:0,opening_equity:-1000};
const settled={available:600,reserved:0,provider_cleared:400,opening_equity:-1000};

test('opening accounts balanced and tenants separate',t=>{
  const {ledger}=setup(t);invariant(ledger,A.tenant,start);invariant(ledger,B.tenant,start);
});
test('integer cents and bounded BRL contract',t=>{
  const {ledger}=setup(t);
  for(const amount of [0,-1,1.2,NaN,Infinity,'400',Number.MAX_SAFE_INTEGER]) assert.throws(()=>ledger.reserve(A,request('x',amount)),WorkflowError);
  assert.throws(()=>ledger.reserve(A,{...request(),currency:'USD'}),WorkflowError);
  invariant(ledger,A.tenant,start);
});
test('client cannot override trusted tenant by request parameter',t=>{
  const {ledger}=setup(t);
  assert.throws(()=>ledger.reserve(A,{...request(),tenant:B.tenant}),WorkflowError);
  assert.throws(()=>ledger.reserve({...A,active:false},request()),WorkflowError);
  assert.throws(()=>ledger.reserve({...A,role:'customer'},request()),WorkflowError);
  invariant(ledger,A.tenant,start);invariant(ledger,B.tenant,start);
});
test('reserve and pending message commit together',t=>{
  const {ledger}=setup(t);assert.equal(ledger.reserve(A,request()),'reserved');
  const s=invariant(ledger,A.tenant,reserved);
  assert.deepEqual(s.messages.map(x=>[x.op,x.state]),[['op-1','pending']]);
});
test('durable retry after reopening does not reserve twice',t=>{
  const {ledger,ledgerPath}=setup(t);ledger.reserve(A,request());
  const reopened=new Ledger(ledgerPath);
  try {assert.equal(reopened.reserve(A,request()),'reserved');assert.equal(invariant(reopened,A.tenant,reserved).batches.length,2);}
  finally{reopened.close();}
});
test('idempotency key conflict does not change postings',t=>{
  const {ledger}=setup(t);ledger.reserve(A,request());
  for(const changed of [request('op-1',401),request('op-1',400,'other')]) assert.throws(()=>ledger.reserve(A,changed),WorkflowError);
  invariant(ledger,A.tenant,reserved);
});
test('same operation identifier may belong to different tenants without mixing',t=>{
  const {ledger}=setup(t);ledger.reserve(A,request());ledger.reserve(B,request());
  invariant(ledger,A.tenant,reserved);invariant(ledger,B.tenant,reserved);
});
test('insufficient funds leaves no operation or message',t=>{
  const {ledger}=setup(t);assert.throws(()=>ledger.reserve(A,request('op-1',1001)),WorkflowError);
  assert.equal(ledger.getOperation(A.tenant,'op-1'),undefined);assert.equal(invariant(ledger,A.tenant,start).messages.length,0);
});
test('reservation interruption rolls back all effects',t=>{
  const {ledger}=setup(t);assert.throws(()=>ledger.reserve(A,request(),{interrupt:true}),SimulatedInterruption);
  assert.equal(ledger.getOperation(A.tenant,'op-1'),undefined);assert.equal(invariant(ledger,A.tenant,start).messages.length,0);
});
test('provider accepted: terminal posting and message commit together',t=>{
  const {ledger,provider}=setup(t);ledger.reserve(A,request());
  assert.equal(processMessage(ledger,provider,A.tenant,'op-1'),'settled');
  assert.equal(provider.count(A.tenant),1);
  assert.equal(invariant(ledger,A.tenant,settled).messages[0].state,'done');
});
test('provider authoritative rejection releases reservation without clearing',t=>{
  const {ledger,provider}=setup(t);ledger.reserve(A,request());
  assert.equal(processMessage(ledger,provider,A.tenant,'op-1',{outcome:'rejected'}),'released');
  assert.equal(invariant(ledger,A.tenant,start).messages[0].state,'done');
});
test('timeout after provider acceptance is unknown, not invented success or release',t=>{
  const {ledger,provider}=setup(t);ledger.reserve(A,request());
  assert.equal(processMessage(ledger,provider,A.tenant,'op-1',{timeout:true}),'unknown');
  assert.equal(provider.count(A.tenant),1);assert.equal(invariant(ledger,A.tenant,reserved).messages[0].state,'pending');
  assert.equal(processMessage(ledger,provider,A.tenant,'op-1'),'settled');
  assert.equal(provider.count(A.tenant),1);invariant(ledger,A.tenant,settled);
});
test('interruption after provider acceptance reconciles after local reopen',t=>{
  const {ledger,provider,ledgerPath,providerPath}=setup(t);ledger.reserve(A,request());
  assert.throws(()=>processMessage(ledger,provider,A.tenant,'op-1',{interruptAfterProvider:true}),SimulatedInterruption);
  assert.equal(ledger.getOperation(A.tenant,'op-1').state,'reserved');assert.equal(provider.count(A.tenant),1);invariant(ledger,A.tenant,reserved);
  const l=new Ledger(ledgerPath),p=new ProviderStub(providerPath);
  try {assert.equal(processMessage(l,p,A.tenant,'op-1'),'settled');assert.equal(p.count(A.tenant),1);invariant(l,A.tenant,settled);}
  finally{l.close();p.close();}
});
test('interruption inside final local transaction leaves both posting and outbox unchanged',t=>{
  const {ledger,provider}=setup(t);ledger.reserve(A,request());
  assert.throws(()=>processMessage(ledger,provider,A.tenant,'op-1',{interruptBeforeSave:true}),SimulatedInterruption);
  assert.equal(ledger.getOperation(A.tenant,'op-1').state,'reserved');assert.equal(invariant(ledger,A.tenant,reserved).messages[0].state,'pending');
  assert.equal(processMessage(ledger,provider,A.tenant,'op-1'),'settled');invariant(ledger,A.tenant,settled);
});
test('duplicate message and provider fact remain no-op',t=>{
  const {ledger,provider}=setup(t);ledger.reserve(A,request());
  processMessage(ledger,provider,A.tenant,'op-1');
  for(let i=0;i<4;i++){assert.equal(processMessage(ledger,provider,A.tenant,'op-1'),'settled');assert.equal(ledger.applyFact(provider.query(ledger.getOperation(A.tenant,'op-1'))),'settled');}
  assert.equal(provider.count(A.tenant),1);assert.equal(invariant(ledger,A.tenant,settled).batches.length,3);
});
test('mismatched provider intent or tenant cannot clear ledger',t=>{
  const {ledger}=setup(t);ledger.reserve(A,request());
  const fact={...ledger.getOperation(A.tenant,'op-1'),outcome:'accepted'};
  for(const changed of [{...fact,tenant:B.tenant},{...fact,amount:401},{...fact,destination:'other'}, {...fact,currency:'USD'}]) assert.throws(()=>ledger.applyFact(changed),WorkflowError);
  invariant(ledger,A.tenant,reserved);invariant(ledger,B.tenant,start);
});
test('contradictory terminal outcome never reverses an accepted effect',t=>{
  const {ledger,provider}=setup(t);ledger.reserve(A,request());processMessage(ledger,provider,A.tenant,'op-1');
  assert.throws(()=>ledger.applyFact({...provider.query(ledger.getOperation(A.tenant,'op-1')),outcome:'rejected'}),WorkflowError);
  invariant(ledger,A.tenant,settled);
});

async function concurrent(tasks){
  const barrier=new SharedArrayBuffer(4); const flag=new Int32Array(barrier);
  const handles=tasks.map(task=>{
    const worker=new Worker(new URL('../examples/node-financial-workflow.mjs',import.meta.url),{workerData:{...task,mode:'synthetic-financial-test',barrier}});
    let readyResolve,finishResolve,finishReject;
    const ready=new Promise(r=>{readyResolve=r;});
    const finish=new Promise((r,j)=>{finishResolve=r;finishReject=j;});
    let result;
    worker.on('message',m=>{if(m.ready)readyResolve();else result=m;});
    worker.on('error',e=>{readyResolve();finishReject(e);});
    worker.on('exit',code=>{if(code===0&&result)finishResolve(result);else finishReject(new Error('worker exited before result')); readyResolve();});
    return {worker,ready,finish};
  });
  try {
    await Promise.all(handles.map(h=>h.ready));
    Atomics.store(flag,0,1);Atomics.notify(flag,0);
    return await Promise.all(handles.map(h=>h.finish));
  } finally {
    await Promise.all(handles.map(h=>h.worker.terminate()));
  }
}
test('two simultaneous reservations cannot overspend', {timeout:10000},async t=>{
  const {ledger,ledgerPath}=setup(t);
  const outcomes=await concurrent(['x','y'].map(id=>({task:'reserve',ledgerPath,context:A,request:request(id,700)})));
  assert.equal(outcomes.filter(x=>x.result==='reserved').length,1);
  assert.equal(outcomes.filter(x=>x.error==='WorkflowError'&&x.message==='insufficient funds').length,1);
  invariant(ledger,A.tenant,{available:300,reserved:700,provider_cleared:0,opening_equity:-1000});
});
test('simultaneous same-key reservations commit one intent', {timeout:10000},async t=>{
  const {ledger,ledgerPath}=setup(t);
  const outcomes=await concurrent([1,2].map(()=>({task:'reserve',ledgerPath,context:A,request:request()})));
  assert.deepEqual(outcomes.map(x=>x.result),['reserved','reserved']);
  assert.equal(invariant(ledger,A.tenant,reserved).messages.length,1);
});
test('two worker threads processing same message cause one provider effect and posting', {timeout:10000},async t=>{
  const {ledger,provider,ledgerPath,providerPath}=setup(t);ledger.reserve(A,request());
  const outcomes=await concurrent([1,2].map(()=>({task:'process',ledgerPath,providerPath,tenant:A.tenant,op:'op-1'})));
  assert.deepEqual(outcomes.map(x=>x.result),['settled','settled']);
  assert.equal(provider.count(A.tenant),1);assert.equal(invariant(ledger,A.tenant,settled).batches.length,3);
});

test('destination must be server provisioned for this tenant',t=>{
  const {ledger}=setup(t);
  ledger.provisionDestination(B.tenant,'b-only');
  assert.throws(()=>ledger.reserve(A,request('x',400,'b-only')),WorkflowError);
  invariant(ledger,A.tenant,start);
  assert.equal(ledger.reserve(B,request('x',400,'b-only')),'reserved');
  invariant(ledger,B.tenant,reserved);
});
test('unexpected provider failure retains uncertainty and pending reservation',t=>{
  const {ledger,provider}=setup(t);ledger.reserve(A,request());
  const unavailable={query(){throw new Error('synthetic provider unavailable');}};
  assert.throws(()=>processMessage(ledger,unavailable,A.tenant,'op-1'),/synthetic provider unavailable/);
  assert.equal(ledger.getOperation(A.tenant,'op-1').state,'unknown');
  assert.equal(invariant(ledger,A.tenant,reserved).messages[0].state,'pending');
  assert.equal(processMessage(ledger,provider,A.tenant,'op-1'),'settled');
  invariant(ledger,A.tenant,settled);
});
test('worker independently checks response against intended tenant before effect',t=>{
  const {ledger}=setup(t);ledger.reserve(A,request());ledger.reserve(B,request());
  const wrongFact={...ledger.getOperation(B.tenant,'op-1'),outcome:'accepted'};
  const mistakenProvider={query(){return wrongFact;}};
  assert.throws(()=>processMessage(ledger,mistakenProvider,A.tenant,'op-1'),WorkflowError);
  assert.equal(ledger.getOperation(A.tenant,'op-1').state,'unknown');
  assert.equal(ledger.getOperation(B.tenant,'op-1').state,'reserved');
  invariant(ledger,A.tenant,reserved);invariant(ledger,B.tenant,reserved);
});

test("snapshot stays coherent across another connection committing between reads",t=>{
  const {ledger,ledgerPath}=setup(t);const other=new Ledger(ledgerPath);
  const original=ledger.db.prepare.bind(ledger.db);let interleaved=false;
  try{
    ledger.db.prepare=(sql)=>{
      const stmt=original(sql);
      if(sql.startsWith("SELECT account,SUM(delta)")&&!interleaved){
        return {all(...args){const rows=stmt.all(...args);interleaved=true;other.reserve(A,request());return rows;}};
      }
      return stmt;
    };
    const s=ledger.snapshot(A.tenant);assert.equal(interleaved,true);
    assert.deepEqual(s.balances,start);assert.equal(s.messages.length,0);assert.equal(s.batches.length,1);
    ledger.db.prepare=original;invariant(ledger,A.tenant,reserved);
  } finally {ledger.db.prepare=original;other.close();}
});
