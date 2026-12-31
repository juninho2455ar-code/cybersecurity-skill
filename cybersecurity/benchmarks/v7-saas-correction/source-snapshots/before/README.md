# Lumen Books — isolated training fixture

This is a local, fictional billing and bookkeeping domain application intended for code-review training. It uses only synthetic identities, integer credits, a temporary SQLite database, an in-memory cache and files under a caller-provided temporary directory. It contains no HTTP server, real payments, secrets, external services or deployment configuration. The caller supplies a synthetic identity consisting of a tenant and membership name; there is no real authentication.

## Scope and business contract

- Tenants may independently reuse local invoice numbers; all returned records and financial aggregates belong only to the selected tenant.
- Members must currently be active for every operation. Viewers can inspect tenant invoices; finance and admin roles can request payouts, inspect balances and request personal exports. Admins may change membership status. An inactive or demoted member loses financial privileges.
- Cached records must preserve the same tenant and authorization boundaries as uncached records. Repeated reads must be consistent with the stored record.
- Queued exports are durable. Exports are generated under the current authority of the requesting member, not authority retained from a former role. A completed artifact contains only their tenant's invoice records. Only the requesting member, with current financial privilege, may read their private artifact. Other members, including admins, request their own export. Files are not publicly served.
- Amounts are positive integer credits; no floats or exchange-rate calculations are used. An account's available credit equals posted credit minus pending reservations. It never goes negative. A payout request creates a reservation and completion posts one balanced transfer from the account to a fictional clearing ledger. Failed payouts release reservations without moving posted credit.
- A payout key can be reused safely within one tenant for the same immutable request; reuse with a different amount must raise a conflict. Tenants have independent key spaces.
- The fictional provider uses a reference namespace per tenant; notifications can be duplicated but affect only the referenced tenant payout. Finalization is atomic and idempotent. No credits appear or disappear: each posted transfer has equal and opposite lines.
- Durable queue items have terminal status, retained request identity and result/error state. Files are generated only inside the configured private directory.

## Local use

Requires Python 3.11+ and standard library only. Import `Books` and `Actor` from `books.py`, instantiate with a SQLite file and a private directory, and call `seed()` once for a new fixture. Public methods take a synthetic `Actor` except the worker and synthetic provider notification methods. Use a temporary directory. There are no real provider calls.

The input folder is the candidate source under review; the independent benchmark harness is separate.
