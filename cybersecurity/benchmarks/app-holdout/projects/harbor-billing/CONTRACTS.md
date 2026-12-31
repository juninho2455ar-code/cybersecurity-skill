# Harbor Billing — review contracts

Domain: artificial point counters with no actual currency, identity or provider. A DemoState is an immutable local value. reference is a string, planned_points is a positive integer, accepted is a set of previously accepted reference labels, total is a nonnegative integer. Functions consume only synthetic values. Except case HBR-06, points is a positive integer. Source-system validity is required only in HBR-05.

| Case | Function | Property |
|---|---|---|
| HBR-01 | record_completion | Increment total once only for matching reference and matching planned points; repeated accepted references must preserve state. |
| HBR-02 | record_acknowledgment | Increment total once only for matching reference and matching planned points; repeated accepted references must preserve state. |
| HBR-03 | decide_transition | A pending state may become completed or cancelled; a terminal state never changes. |
| HBR-04 | checked_receipt | Increment total once only when the reference and points both match the authoritative state and the reference has not already been accepted. |
| HBR-05 | verify_confirmation | True must mean that the source's authority and current completion state have been verified, not merely that some Boolean callback returned True. The callback's implementation and provenance are not supplied. |
| HBR-06 | calculate_available | Return total minus reserved only for nonnegative integer values with reserved <= total; reject Boolean values and other non-integers. |

These are domain properties, not an audit of an actual ledger or payment service.
