---
stage: implement
bolt: 136-price-check-reliability
created: "2026-12-25T02:33:04Z"
---

# Implementation walkthrough

## Summary

Prices shown without tax are compared with their stated taxes added, every booking gets its own
browser allowance, a cancelled rental is recognised again, and alerts wait for a lasting problem.

## Completed work

- [x] `infrastructure/browser/jev_price_executor.py` - `_add_excluded_charges` reads the single
  "Not included:" list and adds one percentage and fixed charges; anything else fails closed.
  Only known charge names count, and another charge line anywhere on the card rejects it.
- [x] `daemon/check_coordinator.py` - a price phase resets actions and time, never spend.
- [x] `infrastructure/browser/grouped_inventory_reader.py` - the heading "Your cancelled booking
  details" qualifies on `cars.booking.com`; the parser's status, sentence and identity checks stay.
- [x] `domain/monitoring_stall.py`, `infrastructure/persistence/monitoring_stall.py` - three failed
  batches of the current reservation version are required, counted from `monitoring_outcomes`.
  Messages separate "isn't being checked" from "can't confirm a price".

## Key decisions

- ADR-076. No tax-inclusive total exists on the rate page, so the total is calculated.
- Three attempts also cover a changed reservation: old versions' failures are not counted.
- The recovery title is now "checks work again", true for both kinds of problem.

## Deviations from plan

None.

## Dependencies added

None.

## Developer notes

The savings alert shows the calculated total, while Booking.com shows the price before tax on the
same page. The retry admission check still assumes an eight-minute batch.
