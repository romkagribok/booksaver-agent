---
stage: plan
bolt: 134-car-deal-price
created: "2026-12-21T01:28:20Z"
---

# Car deal price implementation plan

1. Mark truncated deal text and discard it before parsing. Require two consecutive
   matching complete samples. Stop on auth loss or verification within existing limits.
2. Keep a single parser for totals and classify failures at the rejection site. Preserve
   exact reward checks, explicit currency evidence and all non-price eligibility gates.
3. Project closed codes into local diagnostics. Use a disposable read-only staging sample
   to identify any supported additional layout. Keep account material on the host.
4. Exercise synthetic readiness transitions, price conflicts, restricted traces, mixed
   outcomes, terminal alternatives and the existing quality gate. No new dependencies.
