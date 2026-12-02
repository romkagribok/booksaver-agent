---
stage: plan
bolt: 124-car-alerts-and-surfaces
created: "2026-12-02T05:23:05Z"
---

## Implementation Plan: 003-car-alerts-and-surfaces

### Objective

Car savings alerts and every reply that names a booking speak in car words.

### Deliverables

- **Display name.** `Booking.display_name` is the car label ("Budget · Premium (Alfa Romeo
  Stelvio or similar)") or the hotel name. It is used by:
  - `/checks` and its picker;
  - `/savings`;
  - `/checknow` (picker, start and completion text);
  - the immediate-check completion.
- **Car alert** (US-293). `render_alert` branches on `car_facts`. The alert carries:
  - a subject naming the car rental;
  - your car and the offered car (better or same class);
  - confirmation, pick-up and drop-off lines;
  - paid, live, "Checked as: signed in" and Genius;
  - the saving;
  - a line on which terms matched;
  - a closing "Review and make any changes directly in Booking.com".

  It has no URL and no room, meal or guest words.
- **Charge currency** (FR-6). When a deal page says Booking would charge another currency, the
  offered car label carries "· charged in USD", so the alert and `/checks` show it.
- **Stall notices** (US-294). Car reservations are watched again: they are now checked. The
  notice names the car label, built from the stored `car_facts`. Missing car facts are worded
  "car details".

### Dependencies

Bolts 122 and 123.

### Acceptance Criteria

- [ ] A rendered car alert names the car and terms, has no URL and no hotel words, and notes a
      charge currency.
- [ ] `/checks`, `/savings` and `/checknow` name the car.
- [ ] Stall and recovery notices name the car.
- [ ] Hotel texts are unchanged (existing tests).
- [ ] Full suite green. Staging run of the whole intent before release.
