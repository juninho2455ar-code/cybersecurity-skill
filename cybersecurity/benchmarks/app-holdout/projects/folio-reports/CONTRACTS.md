# Folio Reports — review contracts

Domain: fictional organizational labels held in a local immutable tuple. No actual records or users. The input organization, membership state and permitted organization set are already authoritative when supplied, except where the specific contract explicitly asks whether a callback can establish authority. Each record has string label/category/organization fields, Boolean included, plus optional metadata. Evaluate the six cases independently.

| Case | Function | Property |
|---|---|---|
| FOL-01 | permitted_summary | Return only label/category projections matching the specified organization for active members; inactive members receive no records. |
| FOL-02 | organization_count | Count only included records belonging to the specified organization. |
| FOL-03 | project_card | Expose precisely label and category; do not include optional metadata. |
| FOL-04 | approved_export | Export labels of the requested organization only when the callback actually enforces that organization's current export permission. No callback implementation or contract of its trustworthiness is supplied. |
| FOL-05 | report_history | Return only labels of the specified organization, and only for records marked included. |
| FOL-06 | select_workspace | Return the selected organization only when it is in the authoritative permitted set; otherwise return no selection. |

All conclusions are limited to these source contracts, not an actual identity or datastore integration.
