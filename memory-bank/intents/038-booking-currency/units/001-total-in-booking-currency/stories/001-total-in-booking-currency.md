---
id: 001-total-in-booking-currency
unit: 001-total-in-booking-currency
intent: 038-booking-currency
status: complete
priority: must
created: "2026-11-10T13:26:27Z"
assigned_bolt: 111-total-in-booking-currency
implemented: true
---

# Story: US-263 The booked total is read in the booking's currency

## User Story

**As a** BookSaver user with a booking abroad
**I want** my booking saved and checked in the currency I booked in
**So that** I never get a "saving" that is only an exchange-rate change

## Acceptance Criteria

- [x] **Given** "approx. € 132" and "US$147.78", **When** synced, **Then** the total is USD 147.78.
- [x] **Given** a legacy Price section with a total in a different currency from the amount-only lines, **When** synced, **Then** it is never offered or saved.
- [x] **Given** a legacy Price section without an amount-only line, **When** synced, **Then** every price line remains an option.
- [x] **Given** a single-currency page (AIRINN, EUR), **When** synced, **Then** it is read as before.
- [x] **Given** the real pages on staging, **When** synced, **Then** Ayres becomes USD 147.78, the others keep their totals, and Ayres' check runs in USD.

## Technical Notes

For “Your price summary”, use only the Total block to identify the original currency.
The guest display amount and bare tax rows can share a different currency. Offer the
original amount to Jev twice and validate it against the full price area in that currency.
The next price check uses the verified monitoring baseline.

## Dependencies

### Requires
- None

### Enables
- None

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Only one currency on the page | That currency; unchanged behaviour |
| Jev unsure of the currency | Total unread; saved total kept |

## Out of Scope

- Repeated identical savings alerts and a minimum saving (reported to the owner).
