async function finalize(db, paymentId) {
    return db.transaction(async tx => {
        const payment = await tx.payments.lock(paymentId);
        if (payment.postingId) return payment.postingId;
        const posting = await tx.postings.insert({
            transactionId: payment.id,
            amountMinor: payment.amountMinor,
            currency: payment.currency
        });
        await db.jobs.insert({ type: "posting-confirmed", postingId: posting.id });
        await tx.payments.attachPosting(payment.id, posting.id);
        return posting.id;
    });
}
