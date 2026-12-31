// Defensive contract for the MongoDB Node driver. No imports of mongodb,
// network, real databases or PSP. Driver/session/Long factory are injected.
// Unit tests use a synthetic transactional adapter; not MongoDB runtime proof.
const MAX_MINOR = 1_000_000_000_000n;
const ID = /^[a-zA-Z0-9_-]{1,80}$/;
class Denied extends Error {}

export const INDEX_REQUIREMENTS = Object.freeze([
  { collection: "accounts", keys: { tenant: 1, account: 1, currency: 1 }, unique: true },
  { collection: "operations", keys: { tenant: 1, operation: 1 }, unique: true },
  { collection: "postings", keys: { tenant: 1, operation: 1, side: 1 }, unique: true },
]);

function validId(x) { return typeof x === "string" && ID.test(x); }
function validRequest(ctx, data) {
  return ctx && ctx.authenticated === true && ctx.authorized === true &&
    validId(ctx.tenant) && validId(ctx.account) &&
    data && Object.keys(data).sort().join(",")==="amountMinor,currency,operation" &&
    validId(data.operation) && data.currency==="BRL" &&
    typeof data.amountMinor==="bigint" && data.amountMinor>0n && data.amountMinor<=MAX_MINOR;
}

// Preconditions (must be verified by actual project, not inferred here):
// - ctx is from a trusted server identity/ownership decision, never deserialized
//   from client input. Account privilege revalidated near the effect.
// - unique indexes above, collection schema validates bounded BSON Long amounts,
//   supported replica set/sharded transaction topology, and preexisting accounts.
// - longFromString is the MongoDB driver's BSON Long.fromString adapter;
//   tests supply a BigInt-only imitation. No external PSP calls in callbacks.
export async function reserveMongo({client, accounts, operations, postings, longFromString}, ctx, data) {
  // Freeze the verified primitive context and intent before any await/retry.
  // The caller may retain mutable objects; never re-read them inside a transaction.
  if (!ctx || !data || Object.keys(data).sort().join(",")!=="amountMinor,currency,operation") return {status:"denied"};
  const principal=Object.freeze({tenant:ctx.tenant,account:ctx.account,authenticated:ctx.authenticated,authorized:ctx.authorized});
  const intent=Object.freeze({operation:data.operation,currency:data.currency,amountMinor:data.amountMinor});
  if (!validRequest(principal,intent)) return {status:"denied"};
  let session;
  const amount=intent.amountMinor.toString();
  const key={tenant:principal.tenant,operation:intent.operation};
  try {
    session=client.startSession();
    const result=await session.withTransaction(async()=>{
      const previous=await operations.findOne(key,{session,projection:{account:1,currency:1,amount:1,status:1}});
      if(previous) {
        if(previous.account!==principal.account || previous.currency!==intent.currency || previous.amount!==amount)
          throw new Denied("request mismatch");
        // This routine only represents the reservation, never confirmation of PSP execution.
        return {status:previous.status==="reserved"?"reserved":"indeterminate"};
      }
      await operations.insertOne({...key,account:principal.account,currency:intent.currency,amount,status:"reserved"},{session});
      const accountKey={tenant:principal.tenant,account:principal.account,currency:intent.currency,
        available:{$gte:longFromString(amount)},reserved:{$lte:longFromString((MAX_MINOR-intent.amountMinor).toString())}};
      const r=await accounts.updateOne(accountKey,{$inc:{
        available:longFromString((-intent.amountMinor).toString()),reserved:longFromString(amount)}},{session});
      if(r.modifiedCount!==1)throw new Denied("reservation unavailable");
      await postings.insertMany([
        {...key,currency:intent.currency,account:principal.account,side:"available",delta:longFromString((-intent.amountMinor).toString())},
        {...key,currency:intent.currency,account:principal.account,side:"reserved",delta:longFromString(amount)}
      ],{session,ordered:true});
      return {status:"reserved"};
    },{readConcern:{level:"snapshot"},writeConcern:{w:"majority"},readPreference:"primary"});
    return result && result.status==="reserved"?result:{status:"indeterminate"};
  } catch(e) {
    // Duplicate key, timeout, unknown commit and unexpected failures are not
    // reported as completed. Re-read by the SAME operation in an authorized
    // reconciliation flow; never generate a new request ID or send a PSP effect.
    return e instanceof Denied?{status:"denied"}:{status:"indeterminate"};
  } finally {
    if(session) {try {await session.endSession();}catch{}}
  }
}
