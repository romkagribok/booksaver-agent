---
stage: plan
bolt: 136-price-check-reliability
created: "2026-12-25T02:18:24Z"
---

# Implementation plan

1. `jev_price_executor.py`: when Jev surely says "excluded" and names a line, parse the one
   "Not included:" statement in code and add its charges to the grounded whole-stay total.
2. `check_coordinator.py`: a price phase resets actions and time; spend stays cumulative.
3. `grouped_inventory_reader.py`: accept the heading "Your cancelled booking details" on a car
   page. The parser keeps its status, sentence and identity checks.
4. `monitoring_stall.py` (domain and persistence): count failed batches since the last
   conclusive result from the existing outcome rows; require three; separate the wording.
5. Tests for each rule, then a replay of every reservation on cloned production state with the
   candidate image, repeated until each has a verified price or a true negative.
6. ADR-076 records the tax and allowance decisions.

After release, read back three scheduled batches before closing the bolt.
