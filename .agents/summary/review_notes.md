# Review Notes

## Consistency Check

### No critical inconsistencies found.

Minor observations:

1. **`test_checker.py` currently fails to import** due to `ModuleNotFoundError: No module named 'aiohttp'` when run via `python3 -m pytest` without the `src/` virtualenv active. The tests also mock synchronous paths against an async implementation. These tests are excluded from the standard run (`--ignore=tests/test_checker.py`) until they are rewritten or formally marked as legacy/skipped.

2. **`ScrapingResult` is defined but unused.** The model exists in `models.py` and is imported in `browser_scraper.py` but `BrowserWebChecker.go()` does not construct or return it.

3. **`ExtractionConfig` is defined but not wired in.** `ContentExtractor` uses hardcoded selectors rather than accepting an `ExtractionConfig` instance.

---

## Completeness Check

### Areas with limited documentation coverage

1. **Scheduling / deployment.** No documented approach to running the script periodically (cron, GitHub Actions schedule, systemd timer, etc.).

2. **`CookieConsentHandler` selector list.** The full `CONSENT_SELECTORS` list is not surfaced in documentation. If the consent dialog changes platform, knowing which selectors to update is useful.

3. **No logging configuration.** `LOG_LEVEL` in `.env` has no effect — `main.py` does not call `logging.basicConfig()`. Log output defaults to `WARNING` level on `stderr`.

---

## Resolved Since Initial Generation

| Item | Resolution |
|---|---|
| Duplicate Discord notifications on every run | Fixed: `site_last_changed[:19] > db_last_changed[:19]` (both sides truncated) |
| Wrong DOM selectors — extracting news sidebar items | Fixed: rewritten `ContentExtractor` using `env-card` / `env-ui-text-subheading` selectors |
| Booking URL missing | Fixed: `ContentExtractor` now navigates to movie sub-page to retrieve it |
| Navigation timeouts killing runs | Mitigated: 45s timeout + one retry on both listing page and sub-page |
| `debug_page.py` undocumented | Fixed: added to README troubleshooting section |
| `test_full_scraping_workflow` calling non-existent `validate_extracted_data` | Fixed in `test_integration.py` |
| `test_browser_config_defaults` asserting stale 30000ms timeout | Fixed to 45000ms |
| `test_discord_notfiier.py` env leaking into missing-webhook test | Fixed: patch `load_dotenv` at import site |
| `test_send_message_content` making real HTTP requests | Fixed: patch `src.discord_notifier.DiscordWebhook` |
| No tests for title parsing or datetime parsing | Added `tests/test_content_extractor.py` |
| No test for change-detection comparison logic | Added `TestChangeDetection` in `tests/test_content_extractor.py` |
| `discord-webhook==1.3.1` incompatible with Python 3.9 | Downgraded to `1.3.0` |

---

## Remaining Recommendations

| Priority | Recommendation |
|---|---|
| Medium | Add `logging.basicConfig()` to `main.py` to make `LOG_LEVEL` functional |
| Medium | Either wire `ExtractionConfig` into `ContentExtractor` or remove the model |
| Medium | Either use `ScrapingResult` as the return type of `go()` or remove it |
| Medium | Document a scheduling example (cron / GitHub Actions) in README |
| Low | Fix or formally skip `test_checker.py` legacy tests |
