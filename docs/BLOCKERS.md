# Blockers

## B-001 IMPPAT refuses scripted access (RESOLVED 2026-12-08 by supplying a built copy)

> **Resolution:** the user copied the previously built `data/raw` and `data/processed` folders into the project. All 58 files in the committed `data/manifest.json` match their recorded SHA-256 byte-for-byte, and the stored phase-4 results equal `docs/phase4_results.md`. The scripted crawl is still blocked (not retried, not circumvented); the data are IMPPAT-licensed (CC BY-NC-ND 4.0), local use only. See DECISION_LOG D-011. The text below is the original blocker record.

- **What:** `https://cb.imsc.res.in/imppat/` (and `/robots.txt`) now answers every non-browser request with a Cloudflare "Just a moment..." challenge, HTTP 403. The README's crawl worked in October 2026.
- **What was NOT done:** no attempt to defeat the challenge (no spoofed browser, no challenge solver, no automation of a browser session). Doing so would circumvent the site's bot protection.
- **Also:** the repository ships no data (`data/raw`, `data/processed` are git-ignored for licence reasons) and no built copy exists on this computer.
- **Impact:** the original IMPPAT/SwissADME knowledge graph cannot be rebuilt here. The October results in `docs/phase4_results.md` etc. cannot be reproduced locally.
- **Ways to unblock (any one):**
  1. Copy the already-built `data/raw` and `data/processed` folders from the computer that built them into this project folder. The app picks them up automatically (restart the backend).
  2. Ask the IMPPAT authors (IMSc Chennai) for bulk files or written permission, as the README already recommends.
  3. Keep using the open-data fallback below.
- **Workaround in use:** open-data fallback adapter (`ayurveda_kg/opendata.py`), see DECISION_LOG D-006. Every screen that depends on it says so.

## B-002 archive.org read timeout for Sushruta vol. 2 (minor)

`python -m ayurveda_kg.ingest.fetch_all` stopped on a read timeout for one classical text. Only the GraphRAG corpus needs those texts; the core application does not. Re-run the command later (it is idempotent).
