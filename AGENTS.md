# BookSaver repository guidance

## Product and current state

BookSaver Agent is a self-hosted Python daemon/CLI and private Telegram bot. It monitors refundable
Booking.com hotel reservations and free-cancellation car rentals, detects cheaper equivalent offers through browser
automation with bounded Jev model assistance, and reports savings while users manage reservations directly
in Booking.com.

Current scope and delivery status are recorded in `memory-bank/story-index.md`; accepted decisions
are indexed in `memory-bank/standards/decision-index.md`. Historical completed work may be
superseded by later decisions.

## Commands

```bash
pip install -e ".[dev]"
playwright install chromium
npm ci
python3 -m ruff check src tests
python3 -m mypy src
python3 -m pytest
npm run test:aidlc-validator
npm run validate:aidlc
python3 -m booksaver.cli --help
```

Python 3.11+ is required. Runtime dependencies are declared in `pyproject.toml`, pinned for
production in `requirements.lock`, and explained in `memory-bank/standards/tech-stack.md`.

## Non-negotiable boundaries

- Booking.com hotels and car rentals only; registered and candidate offers must be refundable.
- Hotel equivalence requires the same property, stay dates, room type, and occupancy, and the same
  or a better meal plan (ADR-057). Car equivalence requires the same supplier, desk, local times,
  transmission, included extras and payment timing, unlimited mileage and the same or a better
  class (ADR-070).
- Compare currency-aligned, all-in bookable totals; fail closed on ambiguity.
- Never autonomously cancel, reserve, purchase, pay, or submit a final booking action.
- Never orchestrate a rebooking workflow; users act independently in Booking.com.
- Self-hosted owner/invite access only; no public bot or BookSaver-operated backend.
- Keep config, SQLite, cookies, encrypted keys, traces, and snapshots locally controlled.
- Secrets come only from `BOOKSAVER_TYPESAFE_API_KEY`, `BOOKSAVER_SMTP_PASSWORD`,
  `BOOKSAVER_TELEGRAM_BOT_TOKEN`, and `BOOKSAVER_SECRET_KEY`. TypeSafe's Jev is the only model
  provider; its key is required for price checks and account syncs.
- Preserve per-user booking, session, alert, usage, and admin-visibility boundaries.
- Browser-agent actions remain bounded and adapter-guarded; provider output is untrusted.

## Architecture

Keep the single-process, stdlib-first architecture and explicit domain types. Browser automation,
model interpretation, account synchronization, persistence, savings evaluation, notifications, and
access control must stay behind separate module boundaries. Binding architecture and technology
constraints are in:

- `memory-bank/standards/system-architecture.md`
- `memory-bank/standards/tech-stack.md`
- `memory-bank/standards/coding-standards.md`
- `memory-bank/standards/decision-index.md`

## specs.md AI-DLC

The project uses specs.md AI-DLC for accepted requirements and consequential changes:

- `.specsmd/aidlc/` is the installed framework source.
- `.specsmd/aidlc/memory-bank.yaml` is the artifact schema.
- `memory-bank/` is the project source of truth.
- `.agents/skills/`, `.claude/`, and `.cursor/` are tool discovery adapters, not authority.

Start methodology work with the specsmd master agent. Use inception for requirements/design,
construction for approved bolts, and operations for build/deploy/verification. Preserve human
checkpoints and keep `memory-bank/story-index.md` consistent with story changes.

## Working agreement

- Inspect narrowly and preserve unrelated user work.
- Discuss consequential design and security tradeoffs before implementation.
- Use parallel execution workers for independent, bounded work when the environment supports the
  repository's configured worker model; the main agent owns integration and verification.
- Run targeted checks while editing and the full relevant quality gate before handoff.
- After starting or deploying a service, verify process state, logs, health, ports, and dependencies.
- Before merging a pull request, wait for the Codex code review of the final head commit. Run
  `python3 scripts/codex_merge_gate.py PR_NUMBER`; address every unresolved Codex thread with a
  tested fix or evidence-backed disposition, resolve it, and comment `@codex review` to get a clean
  review of any pushed follow-up commit. A missing, stale, or unfinished review is blocked, not a
  clean pass. One owner-approved exception: when Codex itself reports on the current head that it
  could not run because its usage limit was reached (the gate prints `waived`), proceed to merge and
  deploy. Rely on the full quality gate plus an independent review pass, and record the waiver in
  the release evidence.
- Do not commit, push, merge, deploy, or change external state without the user's explicit approval.
- Use Conventional Commits with a concise single-line subject when approval is given.
