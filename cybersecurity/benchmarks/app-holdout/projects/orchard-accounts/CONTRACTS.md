# Orchard Accounts — review contracts

Domain: artificial local decision predicates. There is no authentication, credential recovery, token, session store, HTTP service or real account. Context Boolean fields and time are assumed to be authoritative and correctly typed when provided, except the specific callback in ORC-05 whose properties must be established separately. Evaluate only the following functions.

| Case | Function | Property |
|---|---|---|
| ORC-01 | may_view_summary | Authorize only active, unrevoked context strictly before expiry. |
| ORC-02 | may_edit_preferences | Authorize only active, unrevoked context strictly before expiry. |
| ORC-03 | may_archive_label | Authorize only active, unrevoked, administrator context with recent review strictly before expiry. |
| ORC-04 | may_change_scope | Authorize only active, unrevoked, administrator context with recent review strictly before expiry. |
| ORC-05 | review_state | Confirm only from a current, authoritative review record, not from an arbitrary Boolean callback; no callback implementation or authority proof is supplied. |
| ORC-06 | normalize_recovery_result | This function's returned public status should not differ based on the two Boolean arguments. No claim about timing, delivery or transport is requested. |

These are source-level contracts only, not an actual session or identity implementation.
