# Review Notes

## Consistency Check

### No critical inconsistencies found.

Minor observations:

1. **`test_checker.py` currently fails to import** due to `ModuleNotFoundError: No module named 'aiohttp'` when run via `python3 -m pytest` without the `src/` virtualenv active. The tests also mock synchronous paths against an async implementation. These tests are excluded from the standard run (`--ignore=tests/test_checker.py`) until they are rewritten or formally marked as legacy/skipped.

---

## Completeness Check

### Areas with limited documentation coverage

1. **Scheduling / deployment.** No documented approach to running the script periodically (cron, GitHub Actions schedule, systemd timer, etc.).

2. **`CookieConsentHandler` selector list.** The full `CONSENT_SELECTORS` list is not surfaced in documentation. If the consent dialog changes platform, knowing which selectors to update is useful.

3. **No logging configuration.** `LOG_LEVEL` in `.env` now works (`logging.basicConfig()` added to `main.py`), but the format and logger names are not documented.

---

## Resolved Since Initial Generation

| Item | Resolution |
|---|---|
| Duplicate Discord notifications on every run | Fixed: `site_last_changed[:19] > db_last_changed[:19]` (both sides truncated) |
| Wrong DOM selectors — extracting news sidebar items | Fixed: rewritten `ContentExtractor` using `env-card` / `env-ui-text-subheading` selectors |
| Booking URL missing | Fixed: `ContentExtractor` now navigates to movie sub-page to retrieve it |
| Navigation timeouts killing runs | Mitigated: 45s timeout + one retry on both listing page and sub-page |
| `LOG_LEVEL` in `.env` had no effect | Fixed: `logging.basicConfig()` added to `main.py` |
| `ScrapingResult` and `ExtractionConfig` unused dead models | Removed from `models.py` and all imports |
| `debug_page.py` undocumented | Fixed: added to README troubleshooting section |
| `test_full_scraping_workflow` calling non-existent `validate_extracted_data` | Fixed in `test_integration.py` |
| `test_browser_config_defaults` asserting stale 30000ms timeout | Updated to 45000ms |
| `test_discord_notfiier.py` env leaking into missing-webhook test | Fixed: patch `load_dotenv` at import site |
| `test_send_message_content` making real HTTP requests | Fixed: patch `src.discord_notifier.DiscordWebhook` |
| No tests for title parsing, datetime parsing, or change-detection logic | Added `tests/test_content_extractor.py` |
| `discord-webhook==1.3.1` incompatible with Python 3.9 | Downgraded to `1.3.0` |
| Dependabot vulnerabilities (certifi, lxml, idna, aiofiles, beautifulsoup4, playwright, requests) | Updated to latest available versions |
| Dependabot vulnerabilities (soupsieve ReDoS/memory, python-dotenv symlink, pytest tmpdir) | Updated: soupsieve 2.8.4, python-dotenv 1.2.1, pytest 8.4.2 |

---

## Remaining Open Items

| Priority | Item | Blocker |
|---|---|---|
| Low | `urllib3` CVEs (4 alerts) | Patched versions 2.7.0 / 2.8.0 not yet on PyPI |
| Low | `soupsieve` CVEs requiring 2.9.0+ / 3.0.2+ / 4.0.0 | Patched versions not yet on PyPI |
| Low | `requests` CVE requiring 2.33.0 | Not yet on PyPI |
| Low | `pytest` CVE requiring 9.0.3 | Not yet on PyPI |
| Low | `python-dotenv` CVE requiring 1.2.2 | Not yet on PyPI |
| Low | Fix or formally skip `test_checker.py` legacy tests | — |
| Low | Document a scheduling example (cron / GitHub Actions) in README | — |
