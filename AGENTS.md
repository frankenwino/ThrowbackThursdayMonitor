# AGENTS.md — ThrowbackThursdayMonitor

> Detailed documentation is in [`.agents/summary/index.md`](.agents/summary/index.md).

## What This Repo Does

Monitors Borås Bio Röda Kvarn's Throwback Thursday cinema page. On each run it launches a headless Chromium browser, handles the Swedish cookie consent dialog, checks whether the page's last-changed date is newer than what's stored in `src/db.json`, and — if it is — extracts the movie details and posts a Discord embed notification.

---

## Directory Layout

```
src/
├── main.py                        # Entry point — asyncio.run(main())
├── browser_scraper.py             # BrowserWebChecker — primary orchestrator
├── checker.py                     # WebChecker — legacy HTTP scraper (not active)
├── discord_notifier.py            # Discord webhook wrapper
├── models.py                      # Dataclasses: MovieData, ConsentResult, BrowserConfig, etc.
└── browser_automation/
    ├── browser_engine.py          # Playwright lifecycle (Browser → Context → Page)
    ├── consent_handler.py         # Cookie consent dialog detection + click
    └── content_extractor.py       # DOM extraction: title, datetime, location, booking URL
tests/
├── test_browser_automation.py     # Unit + property-based tests (hypothesis)
├── test_integration.py            # Integration tests (needs live browser)
├── test_checker.py                # Legacy WebChecker unit tests (some are stale — see below)
└── test_discord_notfiier.py       # DiscordNotifier tests (note: filename typo)
debug_page.py                      # Standalone Playwright debug script (not imported anywhere)
```

---

## Key Entry Points

- **Run the scraper**: `cd src && python main.py`
- **Target URL** is hardcoded in `main.py`; `db_file_path` is `src/db.json`
- **Active code path**: `main.py → BrowserWebChecker.go()` in `browser_scraper.py`
- **Legacy path**: `checker.py::WebChecker` — kept for reference; `browser_scraper.py` exports `WebChecker = BrowserWebChecker` as a compatibility alias

---

## Repo-Specific Patterns

### `pytest.ini` sets `pythonpath = src`
Imports inside `src/` work without package prefixes (`from checker import WebChecker`, not `from src.checker import ...`). Tests in `tests/` that import from `src.checker` break this convention and may hit import issues.

### `asyncio_mode = auto`
All `async def test_*` functions run automatically as async tests — no `@pytest.mark.asyncio` needed.

### Error reporting goes to Discord
Any unhandled exception inside `BrowserWebChecker.go()` is caught, formatted with the file path and exception type, and sent as a plain-text Discord message. The `finally` block always cleans up the browser.

### Single-page extraction
`BrowserWebChecker` extracts title, datetime, location, booking URL, and movie URL from the main listing page in one navigation. The old `WebChecker` made a second HTTP request to each movie sub-page — that no longer happens.

### Resource blocking
`BrowserAutomationEngine` aborts image and font requests by default (`block_images=True`, `block_fonts=True`). The target page is data-only so this is safe and speeds up loads.

### Change detection uses string prefix comparison
`site_last_changed[:19] > db_last_changed[:19]` — first 19 chars of ISO 8601, avoiding timezone suffix differences.

---

## Configuration

Only `DISCORD_WEBHOOK_URL` is required. Copy `.env.example` to `.env`.

| Variable | Required | Notes |
|---|---|---|
| `DISCORD_WEBHOOK_URL` | Yes | Discord incoming webhook URL |
| `HEADLESS_BROWSER` | No | Set `false` to show browser window (default: `true`) |
| `LOG_LEVEL` | No | Currently has no effect — no `logging.basicConfig()` in `main.py` |

---

## Known Issues

- **`test_checker.py` async mocking is stale.** `WebChecker.download_html`, `open_db_file`, and `write_db_file` are now async (`aiohttp`/`aiofiles`), but the tests still mock synchronous paths. They likely pass by accident.
- **`ScrapingResult` and `ExtractionConfig`** are defined in `models.py` but not wired into active code.
- **`LOG_LEVEL` in `.env` has no effect** because `main.py` does not call `logging.basicConfig()`.
- **Scheduling is external.** The script runs once and exits. `CHECK_INTERVAL` in `.env` is informational only.

---

## Custom Instructions
<!-- This section is for human and agent-maintained operational knowledge.
     Add repo-specific conventions, gotchas, and workflow rules here.
     This section is preserved exactly as-is when re-running codebase-summary. -->
