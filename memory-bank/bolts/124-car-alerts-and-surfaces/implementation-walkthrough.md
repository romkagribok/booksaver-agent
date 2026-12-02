---
stage: implement
bolt: 124-car-alerts-and-surfaces
created: "2026-12-02T05:34:00Z"
---

## Implementation Walkthrough: 003-car-alerts-and-surfaces

### Summary

Car savings alerts and every reply that names a booking now speak in car words. Hotel texts are
unchanged.

### Structure Overview

- One display name on the booking model feeds all command replies.
- The alert renderer branches to a car renderer.
- Stall notices read the car label from stored car facts.

### Completed Work

- [x] `src/booksaver/domain/models.py`: `Booking.display_name` (the car label or the property
  name).
- [x] `src/booksaver/application/savings_pipeline.py`: car alert with:
  - a subject naming the supplier's car rental;
  - your car and the offered car (better or same class);
  - confirmation, pick-up and drop-off desk and times;
  - paid, live, signed-in and Genius lines;
  - the saving and the matched terms;
  - the review-in-Booking closing.

  It has no rooms, meals or links.
- [x] `src/booksaver/infrastructure/browser/car_price_runtime.py`: the offered car label carries
  "· charged in XXX" when Booking would charge another currency (FR-6).
- [x] `src/booksaver/infrastructure/telegram/check_now.py`, `commands_readonly.py`,
  `src/booksaver/daemon/check_coordinator.py`: replies use `display_name`.
- [x] `src/booksaver/monitor/search_check_job.py`: car wording for "no equivalent rental".
- [x] `src/booksaver/infrastructure/persistence/monitoring_stall.py`,
  `src/booksaver/domain/monitoring_stall.py`: cars are watched for stalls, named by their label,
  and missing car facts read as "car details".
- [x] `AGENTS.md`: product boundaries cover car rentals and ADR-070.

### Key Decisions

- **Charge currency on the offered car label:** it reaches the alert and `/checks` without a new
  field through validation, selection and check history.
- **Formatting stays in the application layer:** car times are formatted there, with no import
  from the Telegram layer.

### Deviations from Plan

None.
