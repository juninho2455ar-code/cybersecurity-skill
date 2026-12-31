def obtain_receipt(store, tenant, key, request):
    with store.transaction() as tx:
        prior = tx.receipts.lock_key(tenant, key)
        if prior is not None:
            matches = (
                prior.payer == request.payer
                and prior.total_minor == request.total_minor
                and prior.currency == request.currency
            )
            if not matches:
                raise Conflict("request mismatch")
            return prior.receipt_id
        return tx.receipts.insert(
            tenant, key, request.payer, request.total_minor, request.currency
        ).receipt_id
