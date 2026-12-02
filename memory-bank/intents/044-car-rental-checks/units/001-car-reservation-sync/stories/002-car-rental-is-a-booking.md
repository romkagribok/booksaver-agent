---
id: 002-car-rental-is-a-booking
unit: 001-car-reservation-sync
intent: 044-car-rental-checks
status: complete
priority: must
created: "2026-12-02T02:47:58Z"
assigned_bolt: 122-car-reservation-sync
implemented: true
---

# Story: US-287 A car rental is stored as a booking

## User Story

**As a** BookSaver maintainer
**I want** cars stored in the same `bookings` table as hotels
**So that** checks, savings and Jev spend work for cars without parallel tables

## Acceptance Criteria

- [x] **Given** the current schema, **When** migrated, **Then** `product_type` allows `car`, car columns exist and every hotel row is kept unchanged.
- [x] **Given** a car row, **When** saved without depot, times, supplier, class, transmission or payment timing, **Then** the database rejects it.
- [x] **Given** a hotel row, **When** saved without its hotel facts, **Then** the database still rejects it.
- [x] **Given** a car booking, **When** check history, savings and Jev runs are written for it, **Then** they use the existing tables.

## Technical Notes

Rebuild `bookings` like `_migrate_v7`; CHECK constraints per product type; `account_reservations` gains the same car columns (nullable) and `product_type`.

## Dependencies

### Requires
- None

### Enables
- Later stories in this intent

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Downgrade | Not supported, as for earlier rebuilds; nightly copy is the rollback |

## Out of Scope

- Other product types (flights, attractions).
