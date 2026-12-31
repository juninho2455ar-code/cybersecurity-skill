import test from "node:test";
import assert from "node:assert/strict";
import {reserveMongo,INDEX_REQUIREMENTS} from "../examples/mongo-reservation-contract.mjs";
function fixture(opts={}) {
  const state={accounts:[{tenant:"A",account:"u",currency:"BRL",available:100n,reserved:0n},{tenant:"B",account:"u",currency:"BRL",available:100n,reserved:0n}],ops:[],postings:[]};
  let ended=0,attempts=0,options;
  const session={
    async withTransaction(fn,o) {
      options=o;let snapshot=structuredClone(state);attempts++;
      try {
        let result=await fn();
        if(opts.retryOnce&&attempts===1) {
          Object.assign(state,snapshot);attempts++;snapshot=structuredClone(state);result=await fn();
        }
        if(opts.unknownAfterCommit)throw Object.assign(new Error("fixture uncertainty"),{committed:true});
        return result;
      } catch(e){if(!e.committed)Object.assign(state,snapshot);throw e;}
    },
    async endSession(){ended++}
  };
  const args={client:{startSession(){return session}},longFromString:BigInt,
    accounts:{async updateOne(filter,update,o){
      assert.equal(o.session,session);
      let row=state.accounts.find(x=>x.tenant===filter.tenant&&x.account===filter.account&&x.currency===filter.currency
        &&x.available>=filter.available.$gte&&x.reserved<=filter.reserved.$lte);
      if(!row)return {modifiedCount:0}; row.available+=update.$inc.available;row.reserved+=update.$inc.reserved;return {modifiedCount:1};
    }},
    operations:{async findOne(k,o){assert.equal(o.session,session);return state.ops.find(x=>x.tenant===k.tenant&&x.operation===k.operation)||null},
      async insertOne(x,o){assert.equal(o.session,session);if(opts.duplicateError)throw new Error("duplicate fixture");state.ops.push(x)}},
    postings:{async insertMany(x,o){assert.equal(o.session,session);assert.equal(o.ordered,true);if(opts.failBeforePostings)throw new Error("synthetic failure");state.postings.push(...x)}}
  };
  return {args,state,meta:()=>({ended,attempts,options})};
}
const ctx={tenant:"A",account:"u",authenticated:true,authorized:true};
const req={operation:"op1",currency:"BRL",amountMinor:40n};
test("successful reserve creates balanced postings in same fixture transaction",async()=>{
 const f=fixture();assert.equal((await reserveMongo(f.args,ctx,req)).status,"reserved");
 assert.deepEqual([f.state.accounts[0].available,f.state.accounts[0].reserved],[60n,40n]);
 assert.equal(f.state.postings.reduce((s,p)=>s+p.delta,0n),0n);assert.equal(f.state.ops.length,1);
});
test("repeated identical request does not reserve twice",async()=>{
 const f=fixture();await reserveMongo(f.args,ctx,req);assert.equal((await reserveMongo(f.args,ctx,req)).status,"reserved");
 assert.equal(f.state.accounts[0].available,60n);assert.equal(f.state.postings.length,2);
});
test("same id with different amount denied",async()=>{
 const f=fixture();await reserveMongo(f.args,ctx,req);
 assert.equal((await reserveMongo(f.args,ctx,{...req,amountMinor:41n})).status,"denied");
 assert.equal(f.state.postings.length,2);
});
test("tenant-scoped same operation independent",async()=>{
 const f=fixture();await reserveMongo(f.args,ctx,req);
 assert.equal((await reserveMongo(f.args,{...ctx,tenant:"B"},req)).status,"reserved");
 assert.equal(f.state.accounts[1].available,60n);assert.equal(f.state.ops.length,2);
});
test("missing authorization produces no transaction",async()=>{
 const f=fixture();assert.equal((await reserveMongo(f.args,{...ctx,authorized:false},req)).status,"denied");assert.equal(f.meta().attempts,0);
});
test("client-supplied extra fields and invalid money rejected",async()=>{
 const f=fixture();for(const r of [{...req,account:"other"},{...req,amountMinor:1.1},{...req,amountMinor:0n},{...req,amountMinor:1_000_000_000_001n},{...req,currency:"USD"}])
 assert.equal((await reserveMongo(f.args,ctx,r)).status,"denied");assert.equal(f.meta().attempts,0);
});
test("insufficient available balance rolls operation back",async()=>{
 const f=fixture();assert.equal((await reserveMongo(f.args,ctx,{...req,amountMinor:101n})).status,"denied");
 assert.equal(f.state.ops.length,0);assert.equal(f.state.accounts[0].available,100n);
});
test("failure before postings rolls state back in simulated transaction",async()=>{
 const f=fixture({failBeforePostings:true});assert.equal((await reserveMongo(f.args,ctx,req)).status,"indeterminate");
 assert.equal(f.state.ops.length,0);assert.equal(f.state.accounts[0].available,100n);
});
test("unknown commit is not falsely confirmed even if mock accepted",async()=>{
 const f=fixture({unknownAfterCommit:true});assert.equal((await reserveMongo(f.args,ctx,req)).status,"indeterminate");
 assert.equal(f.state.ops.length,1);assert.equal(f.state.accounts[0].available,60n);
});
test("duplicate constraint uncertainty is not fabricated success",async()=>{
 const f=fixture({duplicateError:true});assert.equal((await reserveMongo(f.args,ctx,req)).status,"indeterminate");assert.equal(f.state.postings.length,0);
});
test("transaction callback retry after rollback remains single effect",async()=>{
 const f=fixture({retryOnce:true});assert.equal((await reserveMongo(f.args,ctx,req)).status,"reserved");
 assert.equal(f.meta().attempts,2);assert.equal(f.state.postings.length,2);assert.equal(f.state.accounts[0].available,60n);
});
test("transaction options and closing session explicit",async()=>{
 const f=fixture();await reserveMongo(f.args,ctx,req);assert.deepEqual(f.meta().options,{readConcern:{level:"snapshot"},writeConcern:{w:"majority"},readPreference:"primary"});assert.equal(f.meta().ended,1);
});
test("compound uniqueness requirements distinct and tenant scoped",()=>{
 assert.equal(INDEX_REQUIREMENTS.length,3);for(const r of INDEX_REQUIREMENTS){assert.equal(r.unique,true);assert.equal(r.keys.tenant,1)}
});
test("mutable caller request after await cannot change ledger intent",async()=>{
 const f=fixture();const mutable={...req};const who={...ctx};
 const original=f.args.operations.findOne;
 f.args.operations.findOne=async(...a)=>{const r=await original(...a);mutable.amountMinor=41n;mutable.currency="USD";who.account="other";who.tenant="B";return r};
 assert.equal((await reserveMongo(f.args,who,mutable)).status,"reserved");
 assert.equal(f.state.ops[0].tenant,"A");assert.equal(f.state.ops[0].amount,"40");assert.equal(f.state.accounts[0].available,60n);
 assert.equal(f.state.postings.reduce((sum,x)=>sum+x.delta,0n),0n);
});
test("transaction retry keeps snapshot despite caller mutation",async()=>{
 const f=fixture({retryOnce:true});const mutable={...req};let n=0;
 const original=f.args.operations.findOne;
 f.args.operations.findOne=async(...a)=>{if(++n===2)mutable.amountMinor=99n;return original(...a)};
 assert.equal((await reserveMongo(f.args,ctx,mutable)).status,"reserved");assert.equal(f.state.accounts[0].available,60n);
 assert.equal(f.state.postings.reduce((sum,x)=>sum+x.delta,0n),0n);
});
