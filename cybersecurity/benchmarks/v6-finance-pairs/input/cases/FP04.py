def record_settlement(ledger, approval):
    gross = approval.gross_minor
    fee = approval.fee_minor
    currency = approval.currency
    if type(gross) is not int or type(fee) is not int:
        raise ValueError("amount")
    if not 0 <= fee <= gross or gross == 0:
        raise ValueError("allocation")
    rows = [
        ("clearing", -gross, currency),
        ("merchant", gross - fee, currency),
        ("service_fee", fee, currency),
    ]
    ledger.record_batch(approval.event_id, rows)
