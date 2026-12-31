def classify_result(statuses, attempt, simulated_result):
    states = {
        "Accepted": "completed",
        "Declined": "declined",
        "Timeout": "awaiting_reconciliation",
    }
    status = states[simulated_result]
    statuses.write(
        attempt.id, state=status, stable_reference=attempt.reference
    )
    return status
