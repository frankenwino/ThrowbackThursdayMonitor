# Dependencies

## Runtime Dependencies

### playwright `1.58.0`
Provides async Chromium browser automation. Required because the target website renders content via JavaScript and displays a cookie consent dialog that must be interacted with before data is accessible. The Chromium browser binary must be installed separately: `playwright install chromium`.

Used by: `BrowserAutomationEngine`, `CookieConsentHandler`, `ContentExtractor`

### aiohttp `24.1.0`
Async HTTP client used in the legacy `WebChecker` for fetching HTML. Configured with a 10-second `ClientTimeout`. Not used by the current `BrowserWebChecker` code path.

Used by: `src/checker.py` (legacy)

### beautifulsoup4 `4.12.3` + lxml `5.3.0`
HTML parsing stack for the legacy scraper. `lxml` is the parser backend passed to `BeautifulSoup(html, 'lxml')`.

Used by: `src/checker.py` (legacy)

### discord-webhook `1.3.1`
Sends Discord notifications via incoming webhook URLs. Provides `DiscordWebhook` and `DiscordEmbed` classes. Response status is checked after `webhook.execute()` and printed to stdout.

Used by: `src/discord_notifier.py`

### aiofiles `24.1.0`
Async file I/O for reading and writing `db.json`. Used in both `BrowserWebChecker` and the legacy `WebChecker`.

Used by: `src/browser_scraper.py`, `src/checker.py`

### python-dotenv `1.0.1`
Loads `.env` file into `os.environ`. Called in `DiscordNotifier.__init__()`. The `.env` file is gitignored; `.env.example` documents the variables.

Used by: `src/discord_notifier.py`

### python-dateutil `2.9.0.post0`
Provides `dateutil.parser.parse()` for flexible ISO 8601 / locale-aware date string parsing.

Used by: `src/checker.py` (legacy `datestring_to_datetime`)

### requests `2.32.4`
Used in the legacy `WebChecker` for `requests.compat.urljoin()` to build absolute movie URLs from relative hrefs.

Used by: `src/checker.py` (legacy)

## Test Dependencies

### pytest `8.3.4`
Test runner. Configured via `pytest.ini`:
- `pythonpath = src` — imports work without package prefix
- `testpaths = tests`
- `asyncio_mode = auto` — all `async def test_*` functions run automatically

### pytest-asyncio `0.24.0`
Enables `async def` test functions and fixtures. `asyncio_mode = auto` in `pytest.ini` removes the need for `@pytest.mark.asyncio` decorators on individual tests.

### hypothesis `6.112.5`
Property-based testing library. Used in `tests/test_browser_automation.py` for `TestPropertyBasedModels`. Configured in `pytest.ini` with `max_examples = 100` and `deadline = 5000`.

## Dependency Map

```mermaid
graph TD
    MAIN["src/main.py"] --> BS["src/browser_scraper.py"]
    BS --> BAE["browser_automation/browser_engine.py"]
    BS --> CCH["browser_automation/consent_handler.py"]
    BS --> CE["browser_automation/content_extractor.py"]
    BS --> DN["src/discord_notifier.py"]
    BS --> MODELS["src/models.py"]

    BAE --> PLAYWRIGHT["playwright"]
    BAE --> MODELS
    CCH --> PLAYWRIGHT
    CCH --> MODELS
    CE --> PLAYWRIGHT
    CE --> MODELS

    DN --> DOTENV["python-dotenv"]
    DN --> DWEBHOOK["discord-webhook"]

    CHECKER["src/checker.py (legacy)"] --> AIOHTTP["aiohttp"]
    CHECKER --> BSoup["beautifulsoup4 + lxml"]
    CHECKER --> AIOFILES["aiofiles"]
    CHECKER --> DATEUTIL["python-dateutil"]
    CHECKER --> REQUESTS["requests (urljoin only)"]
    CHECKER --> DN

    BS --> AIOFILES
```

## Notable Absence

There is no scheduler or daemon framework in the dependencies. The script runs once per invocation and exits. Periodic execution requires an external mechanism (cron, systemd timer, GitHub Actions schedule, etc.).
