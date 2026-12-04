---
version: inventory-908f459
commit: 908f459bb1647be9a199f48d68fa8d124f5fb15b
created: 2026-09-08T22:14:28Z
status: in-progress
---

# Verification: 908f459

## Development and isolated live evidence

Development: **1,839 tests passed**, 52 existing warnings, 44.42 seconds; Ruff source/tests/probe
passed; mypy passed across **117** source files. Independent review added seven post-await
safety/terminal regressions; the 47-test focused set passed with no issues reported.

The caller-preserving normal-coordinator replays used the production image plus candidate source,
isolated state, notification suppression, and serialized browser work. They are not exact-image
staging or deployed-production acceptance.

| Caller case | Result | Duration | Model cost |
| --- | --- | --- | --- |
| Father's changed/current reservations | 2 accepted/discovered; 0 eligible; incomplete; no failure | 151,989 ms | USD 0.373401 |
| Second caller's explicit empty upcoming page | empty_upcoming; 0 accepted/discovered/rejected; incomplete; no failure | 29,390 ms | USD 0 |

The empty outcome was confirmed from authenticated rendered page evidence and remains
non-destructive; saved rows are not removed and no monitoring receipt is granted through absence.
The father result proves accepted current inventory, not price eligibility or a price result.
Neither replay establishes real Telegram delivery or deployment of the candidate image.

## Exact-image offline development verification

Image `booksaver-agent:inventory-908f459` built successfully as
`sha256:508150e8e8f7f3f63d7ae1e56554dbd804cbdd53ad73091594338ff0a7e903b3`, revision
`908f459bb1647be9a199f48d68fa8d124f5fb15b`, size 695,348,113 bytes. All checks passed:
non-root UID 1000; nine dependency pins; clean `pip check`; three matching installed-source SHA
checks; six packaged fixtures; four noVNC assets; owned writable 0700 browser cache; and Chromium
151.0.7922.34 offline `about:blank` launch/close. This verifies image composition and browser startup,
not authenticated account behavior.

## Exact-image staging: passed

All three selected callers passed serially on image 908f459, with notifications disabled and
production volumes mounted read-only. These results are separate from the earlier candidate-source
replays above; the differing accepted counts describe the actual individual runs.

| Caller case | Result | Duration | Model cost |
| --- | --- | --- | --- |
| Explicit-empty invited account | EMPTY; no failure | 17,908 ms | USD 0 |
| Father | OBSERVED; 1 accepted/discovered; 0 eligible; incomplete; no failure | 135,661 ms | USD 0.469008 |
| Owner | OBSERVED; 1 accepted/discovered; 1 eligible; incomplete; no failure | 110,314 ms | USD 0.362544 |

Production baseline 3fa2487 was restored after staging and verified healthy, zero restarts,
OOM false, and public health OK. This is baseline restoration, not candidate production deployment.

## Remaining environment and release verification

- Bugbot identified a filtered-view message edge after staging; five reproductions and a
  presentation-only correction passed 58 targeted tests, Ruff, and mypy over 117 source files.
- The correction's full gate passed: 1844 tests, 52 existing warnings, 44.10 seconds. A new final
  head requires a rebuilt image and smoke verification; staging on 908f459 must not be mislabeled
  as verification of that future image.
- Successful fresh current-head Cursor Bugbot/release gate for corrected PR #50: pending.
- Merge and production rollout: pending; production revision remains `3fa2487`, restored healthy.
- Production image/revision, health, logs, dependencies, port exposure, and caller-path acceptance:
  pending after an authorized rollout. Existing monitoring remains the observation baseline.

The user's conditional authorization covers continuing this sequence. Record each result only
after it is observed; a source-test or isolated replay pass cannot substitute for the remaining
staging, current-head review, or deployed-production gates.

Exact-image development verification recorded: 2026-09-08T22:17:00Z; staging subsequently passed.

All-three-caller staging and review-correction update recorded: 2026-09-08T22:22:25Z.
