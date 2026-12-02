# Documentation Index

## For AI Assistants

This index is the primary file to load when answering questions about ThrowbackThursdayMonitor. It contains enough metadata to determine which file to consult for any specific question, without loading the full documentation set.

---

## Project in One Paragraph

ThrowbackThursdayMonitor is a Python async script that monitors Borås Bio Röda Kvarn's Throwback Thursday cinema page. On each run it launches a headless Chromium browser (Playwright), handles the Swedish cookie consent dialog, extracts the page's last-changed date, and — if the date is newer than what is stored in `src/db.json` — extracts the movie title, screening time, location, and booking URL, then sends a Discord embed notification via webhook.

---

## Documentation Files

### [`codebase_info.md`](codebase_info.md)
**Use for**: file/directory layout, tech stack, dependency versions, environment variables, `db.json` schema, test configuration, understanding the two-scraper history.

Key facts: Python 3.8+, Playwright 1.58, `src/main.py` is the entry point, `DISCORD_WEBHOOK_URL` is the only required env var, `pytest.ini` sets `pythonpath = src` and `asyncio_mode = auto`.

---

### [`architecture.md`](architecture.md)
**Use for**: how components connect, the full execution sequence, design patterns (async context manager, resource blocking, legacy alias, single-page extraction, error reporting to Discord).

Contains: system overview diagram, full sequence diagram, pattern descriptions.

---

### [`components.md`](components.md)
**Use for**: what each class does, which file it lives in, its key methods and behaviours.

Key classes: `BrowserWebChecker` (orchestrator, `browser_scraper.py`), `BrowserAutomationEngine` (`browser_automation/browser_engine.py`), `CookieConsentHandler` (`browser_automation/consent_handler.py`), `ContentExtractor` (`browser_automation/content_extractor.py`), `DiscordNotifier` (`discord_notifier.py`), `WebChecker` (legacy, `checker.py`), `debug_page.py` (standalone debug tool).

---

### [`interfaces.md`](interfaces.md)
**Use for**: method signatures with types, external integration details (boras.se page structure, Discord webhook), `db.json` schema, data flow between components.

---

### [`data_models.md`](data_models.md)
**Use for**: dataclass field definitions, defaults, and semantics. Title parsing rules (three-step regex). Swedish date parsing. `MovieData` → `db.json` mapping via `_to_legacy_format()`.

Key models: `MovieData`, `ConsentResult`, `ScrapingResult` (defined, unused), `BrowserConfig`, `ExtractionConfig` (defined, not wired in).

---

### [`workflows.md`](workflows.md)
**Use for**: step-by-step logic of the main run loop, change detection (string prefix comparison on first 19 chars), consent handling steps, data extraction fallback sequence, Discord notification guards, error reporting path, scheduling note.

---

### [`dependencies.md`](dependencies.md)
**Use for**: why each dependency is present, which files use it, the full dependency graph. Notes the absence of a scheduler.

---

### [`review_notes.md`](review_notes.md)
**Use for**: known issues, documentation gaps, and prioritised recommendations. Covers stale async tests in `test_checker.py`, unused models, missing `logging.basicConfig()`, the typo in the test filename, and scheduling documentation gap.

---

## Quick Reference: Where to Look

| Question | File |
|---|---|
| Where is the entry point? | `codebase_info.md` → `architecture.md` |
| How does the scraper decide to send a notification? | `workflows.md` → Change Detection Logic |
| What fields does the Discord message contain? | `workflows.md` → Discord Notification Workflow |
| How is the cookie consent handled? | `workflows.md` → `components.md` (CookieConsentHandler) |
| What does `db.json` look like? | `interfaces.md` → db.json Schema |
| Why is there a `WebChecker` and a `BrowserWebChecker`? | `codebase_info.md` → Scraper Architecture, `components.md` |
| What env variables are needed? | `codebase_info.md` → Environment Variables |
| Why are some tests probably broken? | `review_notes.md` |
| What models exist and what do they contain? | `data_models.md` |
| How do I add a new CSS selector for extraction? | `components.md` (ContentExtractor) → `data_models.md` (ExtractionConfig) |
| Why does `LOG_LEVEL` in `.env` have no effect? | `review_notes.md` |
