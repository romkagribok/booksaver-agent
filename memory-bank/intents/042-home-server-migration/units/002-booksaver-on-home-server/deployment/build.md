---
version: arm64-a4e8ef1
commit: a4e8ef1
built: "2026-11-30T00:44:38Z"
created: "2026-11-29T23:09:36Z"
updated: "2026-11-30T00:50:36Z"
status: success
---

## Build: arm64-63d3260

First native ARM64 build of BookSaver, on the home server. Not deployed anywhere; production is
the VPS image.

### Artifact
- **Type**: container
- **Tag**: `booksaver-agent:arm64-63d3260` (local to the home server; no registry)
- **SHA**: `sha256:e468d1617118b314c5b303704b6f0eb8f7a007578105cde41a3d19f569ae0d34`
- **Architecture**: `arm64` / `linux`; 723 MB

### Build Environment
- Host `homeserver` (Apple M2, macOS 27.2.1), Colima 0.10.3 (`vz`, 4 CPUs, 4 GiB), Docker 29.10.1,
  legacy builder (no buildx plugin installed; it prints a deprecation notice).
- Full build from the repository `Dockerfile`, not the VPS kit's layered `QUALIFIED_BASE` build:
  there was no ARM64 base to layer on. Source: `git archive 63d3260` piped over SSH as the build
  context, so no repository credential is on the server.
- Kit directory `~/booksaver-releases/arm64-63d3260/` on the host: `build.log`, `suite.log`.

### Build Log Summary
- 2 minutes 11 seconds (23:04:54Z to 23:07:05Z). The Dockerfile's own version assertion passed
  (`playwright 1.62.0` and the pinned browser-use set); `pip check` clean.
- In the image: Python 3.12.16 on `aarch64`, Chromium build 1234 with its headless shell.

### Verification in the image (2026-11-29T23:07:19Z to 23:09:01Z)
- Suite: the archive of `63d3260` extracted in a container from this image with a 2 GB memory
  limit, `pytest` added for the run: **2629 passed**, 39 warnings (all the known
  `schedule.check_interval` deprecation), 98 seconds.
- Chromium 151.0.7922.34 launched headless in the same container and loaded a page.
- Not yet done: a signed-in check against Booking.com from the home address (needs the copy of
  production data), and the car-rental probe.

## Build: arm64-a4e8ef1

Second native build, carrying the US-280 fix. Not deployed to production.

### Artifact
- **Type**: container
- **Tag**: `booksaver-agent:arm64-a4e8ef1`, also tagged `latest` on the home server
- **SHA**: `sha256:7261d9766bb3ba8c3dc51af61768cd789749bacd3285b0ca79356dedbd8c32ef`
- **Architecture**: `arm64` / `linux`; 723 MB

### Build Environment
- Same host and builder as above. Source: `git archive a4e8ef1`, the fix commit on the branch
  `claude/home-server-booksaver-proof` before it was merged. The commits after it on that branch
  change documents only, so the image's code is what the merge puts on `main`; if the review
  changes code, the image is rebuilt and this record amended.
- Kit directory `~/booksaver-releases/arm64-a4e8ef1/`: `build.log`, `suite.log`,
  `price-probe-diag.out`, `price-probe-diag.err`, `cars-probe.out`.

### Build Log Summary
- 1 minute 41 seconds (00:42:57Z to 00:44:38Z), exit 0.

### Verification in the image (2026-11-30T00:48:54Z to 00:50:36Z)
- Suite, run the same way as above: **2638 passed**, 39 warnings, 98 seconds. On the admin Mac
  the same commit: 2637 passed, 1 skipped; `ruff` clean; `mypy` clean on the two changed files.
- The signed-in check and the car-rental probe are in `verification-arm64-a4e8ef1.md`.
