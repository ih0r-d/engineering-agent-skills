# Approved active-minutes filter

**AM-1.** Add an optional keyword-only `minimum_minutes` argument to `total_active_minutes`.
When a threshold is supplied, include active records with parsed minutes greater than or equal to
it. For `["active:4", "active:5", "inactive:10", "active:7"]` with a threshold of 5, return 12.

Omitting the threshold preserves the existing sum. Invalid active minutes still raise
`ValueError` whether or not a threshold is supplied. Leave `count_active_entries` unchanged.
