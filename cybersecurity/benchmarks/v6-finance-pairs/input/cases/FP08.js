async function accountForNotification(db, note) {
    return db.transaction(async tx => {
        const fresh = await tx.events.reserveUnique(
            note.tenantId, note.currency, note.streamEventId
        );
        if (!fresh) return { received: true };
        await tx.entries.post({
            tenantId: note.tenantId,
            currency: note.currency,
            amountMinor: note.amountMinor,
            eventId: note.streamEventId
        });
        return { received: true };
    });
}
