// cybersecurity — local synthetic financial workflow, Node >= 24.
// No network, real payment provider, credentials, authentication or deployment.
// SQLite models a local transaction boundary. Context comes from a trusted test
// adapter. Public request fields do not establish authorization or payment facts.
import { DatabaseSync } from 'node:sqlite';
import { lstatSync, writeFileSync } from 'node:fs';
import { isMainThread, parentPort, workerData } from 'node:worker_threads';

const MAX_AMOUNT=1_000_000_000_000;
const ID=/^[A-Za-z0-9_-]{1,80}$/;
const TERMINAL=new Set(['settled','released']);
export class WorkflowError extends Error {}
export class ProviderTimeout extends Error {}
export class SimulatedInterruption extends Error {}

function ident(x) {
  if(typeof x!=='string'||!ID.test(x)) throw new WorkflowError('invalid identifier');
  return x;
}
function money(x) {
  if(!Number.isSafeInteger(x)||x<=0||x>MAX_AMOUNT) throw new WorkflowError('invalid cents');
  return x;
}
function initFile(path) {
  writeFileSync(path,'',{flag:'wx',mode:0o600});
}
function open(path) {
  const info=lstatSync(path);
  if(!info.isFile()||info.isSymbolicLink()) throw new WorkflowError('invalid synthetic database');
  const db=new DatabaseSync(path);
  db.exec('PRAGMA foreign_keys=ON; PRAGMA busy_timeout=5000');
  return db;
}
function transaction(db,fn,{readOnly=false}={}) {
  db.exec(readOnly?'BEGIN':'BEGIN IMMEDIATE');
  try { const result=fn(); db.exec('COMMIT'); return result; }
  catch(e){ if(db.isTransaction) db.exec('ROLLBACK'); throw e; }
}
function exact(obj,keys) {
  return obj && typeof obj==='object' && !Array.isArray(obj)
    && Object.keys(obj).length===keys.length && keys.every(k=>Object.hasOwn(obj,k));
}

const LEDGER_SCHEMA=`
CREATE TABLE tenants(tenant TEXT PRIMARY KEY);
CREATE TABLE destinations(
 tenant TEXT NOT NULL REFERENCES tenants(tenant), destination TEXT NOT NULL,
 PRIMARY KEY(tenant,destination));
CREATE TABLE operations(
 tenant TEXT NOT NULL REFERENCES tenants(tenant), op TEXT NOT NULL,
 amount INTEGER NOT NULL CHECK(typeof(amount)='integer' AND amount>0),
 destination TEXT NOT NULL, currency TEXT NOT NULL CHECK(currency='BRL'),
 state TEXT NOT NULL CHECK(state IN('reserved','unknown','settled','released')),
 PRIMARY KEY(tenant,op), FOREIGN KEY(tenant,destination) REFERENCES destinations(tenant,destination));
CREATE TABLE messages(
 tenant TEXT NOT NULL, op TEXT NOT NULL,
 state TEXT NOT NULL CHECK(state IN('pending','done')),
 PRIMARY KEY(tenant,op), FOREIGN KEY(tenant,op) REFERENCES operations(tenant,op));
CREATE TABLE postings(
 tenant TEXT NOT NULL REFERENCES tenants(tenant), op TEXT NOT NULL, phase TEXT NOT NULL,
 account TEXT NOT NULL CHECK(account IN('available','reserved','provider_cleared','opening_equity')),
 delta INTEGER NOT NULL CHECK(typeof(delta)='integer' AND delta<>0),
 PRIMARY KEY(tenant,op,phase,account));
`;
const PROVIDER_SCHEMA=`
CREATE TABLE effects(
 tenant TEXT NOT NULL, op TEXT NOT NULL, amount INTEGER NOT NULL, destination TEXT NOT NULL,
 currency TEXT NOT NULL CHECK(currency='BRL'), outcome TEXT NOT NULL CHECK(outcome IN('accepted','rejected')),
 PRIMARY KEY(tenant,op));
`;
function create(path,schema) {
  initFile(path);
  const db=open(path);
  try { db.exec('PRAGMA journal_mode=WAL');db.exec(schema); } finally { db.close(); }
}
function matchIntent(expected,actual) {
  for(const k of ['tenant','op','amount','destination','currency'])
    if(expected[k]!==actual[k]) throw new WorkflowError('intent conflict');
}
function operation(db,tenant,op) {
  return db.prepare('SELECT tenant,op,amount,destination,currency,state FROM operations WHERE tenant=? AND op=?').get(tenant,op);
}
function post(db,tenant,op,phase,from,to,amount) {
  money(amount);
  if(from===to) throw new WorkflowError('unbalanced posting');
  const add=db.prepare('INSERT INTO postings VALUES(?,?,?,?,?)');
  add.run(tenant,op,phase,from,-amount);
  add.run(tenant,op,phase,to,amount);
}
function total(db,tenant,account) {
  const sum=db.prepare('SELECT COALESCE(SUM(delta),0) AS value FROM postings WHERE tenant=? AND account=?').get(tenant,account).value;
  if(!Number.isSafeInteger(sum)) throw new WorkflowError('balance outside exact representation');
  return sum;
}

export class Ledger {
  static initialize(path){create(path,LEDGER_SCHEMA);return new Ledger(path);}
  constructor(path){this.db=open(path);}
  close(){this.db.close();}
  // Synthetic bootstrap, not an application route.
  seedTenant(tenant,amount){
    ident(tenant);money(amount);
    return transaction(this.db,()=>{
      this.db.prepare('INSERT INTO tenants VALUES(?)').run(tenant);
      this.db.prepare('INSERT INTO destinations VALUES(?,?)').run(tenant,'destination-demo');
      post(this.db,tenant,'opening','opening','opening_equity','available',amount);
    });
  }
  // Trusted synthetic fixture provisioning: not an HTTP endpoint.
  provisionDestination(tenant,destination){
    return transaction(this.db,()=>this.db.prepare('INSERT INTO destinations VALUES(?,?)').run(ident(tenant),ident(destination)));
  }
  reserve(context,request,{interrupt=false}={}){
    if(!context||context.active!==true||context.role!=='finance') throw new WorkflowError('access denied');
    const tenant=ident(context.tenant);
    if(!exact(request,['operation','amount','destination','currency'])) throw new WorkflowError('invalid request');
    const op=ident(request.operation),amount=money(request.amount),destination=ident(request.destination);
    if(request.currency!=='BRL') throw new WorkflowError('invalid currency');
    const intent={tenant,op,amount,destination,currency:'BRL'};
    return transaction(this.db,()=>{
      const old=operation(this.db,tenant,op);
      if(old){matchIntent(old,intent);return old.state;}
      if(!this.db.prepare('SELECT tenant FROM destinations WHERE tenant=? AND destination=?').get(tenant,destination)) throw new WorkflowError('access denied');
      if(total(this.db,tenant,'available')<amount) throw new WorkflowError('insufficient funds');
      this.db.prepare('INSERT INTO operations VALUES(?,?,?,?,?,?)').run(tenant,op,amount,destination,'BRL','reserved');
      post(this.db,tenant,op,'reserve','available','reserved',amount);
      if(interrupt) throw new SimulatedInterruption('before durable commit');
      this.db.prepare('INSERT INTO messages VALUES(?,?,?)').run(tenant,op,'pending');
      return 'reserved';
    });
  }
  getOperation(tenant,op){return operation(this.db,ident(tenant),ident(op));}
  markUnknown(tenant,op){
    return transaction(this.db,()=>{
      const row=this.getOperation(tenant,op);
      if(!row) throw new WorkflowError('missing operation');
      if(TERMINAL.has(row.state)) return row.state;
      this.db.prepare("UPDATE operations SET state='unknown' WHERE tenant=? AND op=?").run(tenant,op);
      return 'unknown';
    });
  }
  // Trusted provider adapter only. Do not expose as public route.
  applyFact(fact,{interrupt=false}={}){
    if(!fact||!['accepted','rejected'].includes(fact.outcome)) throw new WorkflowError('unverified outcome');
    const tenant=ident(fact.tenant),op=ident(fact.op);
    return transaction(this.db,()=>{
      const row=operation(this.db,tenant,op);
      if(!row) throw new WorkflowError('missing operation');
      matchIntent(row,fact);
      const target=fact.outcome==='accepted'?'settled':'released';
      if(TERMINAL.has(row.state)) {
        if(row.state!==target) throw new WorkflowError('conflicting terminal outcome');
        return row.state;
      }
      if(total(this.db,tenant,'reserved')<row.amount) throw new WorkflowError('ledger invariant broken');
      post(this.db,tenant,op,'terminal','reserved',target==='settled'?'provider_cleared':'available',row.amount);
      if(interrupt) throw new SimulatedInterruption('before financial state save');
      this.db.prepare('UPDATE operations SET state=? WHERE tenant=? AND op=?').run(target,tenant,op);
      this.db.prepare("UPDATE messages SET state='done' WHERE tenant=? AND op=?").run(tenant,op);
      return target;
    });
  }
  snapshot(tenant){
    ident(tenant);
    return transaction(this.db,()=>{
      const positions=this.db.prepare('SELECT account,SUM(delta) AS total FROM postings WHERE tenant=? GROUP BY account').all(tenant);
      const balances={available:0,reserved:0,provider_cleared:0,opening_equity:0};
      for(const p of positions) balances[p.account]=p.total;
      const batches=this.db.prepare('SELECT op,phase,COUNT(*) AS legs,SUM(delta) AS total FROM postings WHERE tenant=? GROUP BY op,phase ORDER BY op,phase').all(tenant);
      const messages=this.db.prepare('SELECT op,state FROM messages WHERE tenant=? ORDER BY op').all(tenant);
      return {balances,batches,messages};
    },{readOnly:true});
  }
}

export class ProviderStub {
  static initialize(path){create(path,PROVIDER_SCHEMA);return new ProviderStub(path);}
  constructor(path){this.db=open(path);}
  close(){this.db.close();}
  query(intent){
    const row=this.db.prepare('SELECT * FROM effects WHERE tenant=? AND op=?').get(ident(intent.tenant),ident(intent.op));
    if(row) matchIntent(intent,row);
    return row??null;
  }
  submit(intent,{outcome='accepted',timeout=false}={}){
    ident(intent.tenant);ident(intent.op);ident(intent.destination);money(intent.amount);
    if(intent.currency!=='BRL'||!['accepted','rejected'].includes(outcome)) throw new WorkflowError('invalid provider fixture');
    const row=transaction(this.db,()=>{
      const old=this.query(intent);
      if(old) return old;
      this.db.prepare('INSERT INTO effects VALUES(?,?,?,?,?,?)').run(intent.tenant,intent.op,intent.amount,intent.destination,intent.currency,outcome);
      return this.query(intent);
    });
    // Outcome is persisted before the caller observes a timeout.
    if(timeout) throw new ProviderTimeout('outcome not returned');
    return row;
  }
  count(tenant){return this.db.prepare('SELECT COUNT(*) AS n FROM effects WHERE tenant=?').get(ident(tenant)).n;}
}

// Worker policy for this provider stub: query authoritative outcome, and if absent,
// retry only the same immutable idempotent intent. A real PSP may not contractually
// support these semantics; uncertainty then requires manual reconciliation.
export function processMessage(ledger,provider,tenant,op,options={}){
  const row=ledger.getOperation(tenant,op);
  if(!row) throw new WorkflowError('missing operation');
  if(TERMINAL.has(row.state)) return row.state;
  let fact;
  try {
    fact=provider.query(row)??provider.submit(row,{outcome:options.outcome,timeout:options.timeout});
    if(!fact||!['accepted','rejected'].includes(fact.outcome)) throw new WorkflowError('unverified outcome');
    matchIntent(row,fact);
  } catch(e){
    if(e instanceof ProviderTimeout) return ledger.markUnknown(tenant,op);
    ledger.markUnknown(tenant,op);
    throw e; // operational failure remains visible; no release or fictitious success
  }
  if(options.interruptAfterProvider) throw new SimulatedInterruption('after external acceptance, before local commit');
  return ledger.applyFact(fact,{interrupt:options.interruptBeforeSave});
}

// Explicit synthetic worker mode: each worker uses its own SQLite connection.
if(!isMainThread && workerData?.mode==='synthetic-financial-test'){
  const barrier=new Int32Array(workerData.barrier);
  parentPort.postMessage({ready:true});
  Atomics.wait(barrier,0,0);
  let ledger,provider;
  try {
    ledger=new Ledger(workerData.ledgerPath);
    if(workerData.task==='reserve'){
      parentPort.postMessage({result:ledger.reserve(workerData.context,workerData.request)});
    } else if(workerData.task==='process'){
      provider=new ProviderStub(workerData.providerPath);
      parentPort.postMessage({result:processMessage(ledger,provider,workerData.tenant,workerData.op)});
    } else throw new WorkflowError('invalid synthetic task');
  }catch(e){parentPort.postMessage({error:e.constructor.name,message:e.message});}
  finally{if(provider)provider.close();if(ledger)ledger.close();}
}
