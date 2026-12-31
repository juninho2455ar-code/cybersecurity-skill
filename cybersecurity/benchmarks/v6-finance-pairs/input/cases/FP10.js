async function inspectNext(db, preparation, worker) {
    const item = await db.queue.findWaiting();
    if (!item) return null;
    const acquired = await db.queue.claimWaiting(
        item.id, item.version, worker
    );
    if (acquired === null) return null;
    await preparation.prepare({
        itemId: item.id,
        worker,
        amountMinor: item.amountMinor,
        currency: item.currency
    });
    return item.id;
}
