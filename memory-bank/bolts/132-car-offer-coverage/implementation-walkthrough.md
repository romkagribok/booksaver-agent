---
stage: implement
bolt: 132-car-offer-coverage
created: "2026-12-17T15:07:56Z"
---

# Implementation walkthrough

## Summary

A signed-in rental search can report terminal alternatives without changing the equivalent
price. Verified options carry their own evidence to the booking owner's channels.

## Structure overview

Browser observations pass through the domain validator before selection. Alternatives travel
separately through the active check. The existing SQLite trace stores anonymous card decisions.

## Completed work

- [x] `domain/car_terminal.py` and `domain/car_rental.py` classify named airport variations and preserve all other rental gates.
- [x] `infrastructure/browser/car_deal_price.py` reads explicit discounted and dual-currency totals.
- [x] `infrastructure/browser/car_price_runtime.py` and `jev_price_executor.py` prioritize both depot categories and carry bounded decisions.
- [x] `domain/browser_executor.py`, `offer.py`, `check_result.py` and `monitor/search_check_job.py` separate verified alternatives from strict selection.
- [x] `monitor/price_diagnostics.py` projects anonymous evidence for local review.
- [x] `application/savings_pipeline.py` routes each distinct qualifying option without adding savings.
- [x] `daemon/check_coordinator.py` keeps alternative-only observations out of strict price qualification.
- [x] `infrastructure/telegram/check_now.py`, `commands_readonly.py` and `plain_text.py` explain results in car-specific terms.
- [x] `README.md` describes the limit and price source.

## Key decisions

Keep the signed-in search and three-page limit. Only an explicit, matching airport name and
recognized terminal variation qualify. Reward arithmetic corroborates the provider's total.

## Review follow-up

An unread or skipped candidate leaves coverage incomplete. A check with only terminal
alternatives can still notify while retaining a previous strict saving in the current view.
Deal sign-out, bot walls and blocked navigation retain anonymous card decisions and invalidate
the observation. The class limit now reserves space for the booked model if present.

## Deviations from plan

The Telegram completion and history wording also changed because the shared failure message
described hotel rooms and meals to car renters. The strict-price canary now requires at least
one strict validated offer.

## Dependencies added

None.

## Developer notes

The terminal notices share the existing per-check delivery cadence. Only strict results supply
the canonical live price. The local trace records skipped cards as well as verified options.
