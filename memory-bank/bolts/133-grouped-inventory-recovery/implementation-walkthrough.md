---
stage: implement
bolt: 133-grouped-inventory-recovery
created: "2026-12-21T01:30:59Z"
---

# Implementation walkthrough

## Summary

The grouped reader observes car nodes and trip cards together for each rental.
A missed detail leaves coverage incomplete and requires a verified trip before continuing.

## Structure overview

The runtime retains navigation authority. The reader owns traversal and readiness.
The parser validates car routes and facts.

## Completed work

- [x] `src/booksaver/infrastructure/browser/grouped_inventory_reader.py` — fresh snapshots,
  shared retry and detail bounds, verified history restoration, fixed diagnostics.
- [x] `src/booksaver/infrastructure/browser/car_reservation_facts.py` — bounded projection,
  conflicting node rejection, route checks and malformed date handling.
- [x] `src/booksaver/infrastructure/browser/browser_use_inventory_executor.py` — original
  focus and expected history source checks.

## Key decisions

Recheck membership before continuing. Use the existing qualified history action and
wait passively for rendering. Preserve final authentication and all reconciliation gates.

## Deviations from plan

None.

## Dependencies added

None.

## Developer notes

A missed or invalid read can never authorize absence. No trip reload is available.
