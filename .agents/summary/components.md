# Components

## Component Map

```mermaid
classDiagram
    class BrowserWebChecker {
        +url: str
        +db_file_path: Path
        +browser_config: BrowserConfig
        +browser_engine: BrowserAutomationEngine
        +consent_handler: CookieConsentHandler
        +content_extractor: ContentExtractor
        +notifier: DiscordNotifier
        +go() None
        +get_db_last_changed_date() str
        +open_db_file() dict
        +write_db_file(data) None
        +generate_embed(...) DiscordEmbed
        -_to_legacy_format(MovieData) dict
    }

    class BrowserAutomationEngine {
        +config: BrowserConfig
        +playwright: Playwright
        +browser: Browser
        +context: BrowserContext
        +initialize_browser() Browser
        +create_context() BrowserContext
        +navigate_to_page(url) Page
        +cleanup() None
        +is_initialized: bool
        +get_performance_metrics() dict
    }

    class CookieConsentHandler {
        +CONSENT_SELECTORS: list
        +detect_consent_dialog(page) bool
        +handle_consent(page) ConsentResult
        +wait_for_consent_completion(page) None
        -_take_debug_screenshot(page) None
    }

    class ContentExtractor {
        +wait_for_content_load(page) None
        +extract_movie_data(page) MovieData
        +extract_last_changed_date(page) str
        -_extract_from_listing(page) tuple
        -_extract_from_subpage(page, url) tuple
        -_clean_title(text) str
        -_parse_swedish_datetime_long(text) str
        -_parse_swedish_date(text) str
    }

    class DiscordNotifier {
        +webhook_url: str
        +send_message(message) None
        +send_embed(embed) None
    }

    class WebChecker {
        +url: str
        +db_file_path: str
        +notifier: DiscordNotifier
        +download_html(url) str
        +html_to_soup(html) BeautifulSoup
        +get_site_last_changed_date(soup) str
        +get_movie_url(soup) str
        +get_movie_title(soup) str
        +get_booking_url(soup) str
        +get_screening_datetime(soup) datetime
        +get_screening_location(soup) str
        +go() None
    }

    BrowserWebChecker --> BrowserAutomationEngine
    BrowserWebChecker --> CookieConsentHandler
    BrowserWebChecker --> ContentExtractor
    BrowserWebChecker --> DiscordNotifier
    WebChecker --> DiscordNotifier
```

## Component Details

### `BrowserWebChecker` (`src/browser_scraper.py`)
The primary orchestrator. Coordinates the full scrape cycle: browser launch → consent → extraction → change detection → persistence → notification. Instantiated in `main.py` and called via `await go()`. Exports `WebChecker = BrowserWebChecker` as a compatibility alias.

**Key behaviour**: Compares `site_last_changed` (ISO string from the page) with `db_last_changed` (stored in `db.json`) using string prefix comparison on the first 19 characters. Only sends a notification when all four required fields (title, screening_datetime, location, booking_url) are populated.

### `BrowserAutomationEngine` (`src/browser_automation/browser_engine.py`)
Wraps the Playwright async API. Manages the full lifecycle: `Playwright → Browser → BrowserContext → Page`. Blocks image and font resources by default for faster page loads. Implements async context manager protocol (`__aenter__`/`__aexit__`) and always cleans up in its `finally` block even on exception.

**Launch args**: `--no-sandbox`, `--disable-dev-shm-usage`, `--disable-gpu`, `--disable-web-security`, `--disable-features=VizDisplayCompositor` — tuned for containerised/CI environments.

### `CookieConsentHandler` (`src/browser_automation/consent_handler.py`)
Tries a prioritised list of CSS selectors to find and click a consent acceptance button. Covers CookieBot, OneTrust, Cookieyes, and several Swedish-language button text patterns (`"Godkänn alla kakor"`, `"Acceptera alla kakor"`, etc.). Returns a `ConsentResult` dataclass with `success`, `method_used`, and diagnostic fields. Can take a debug screenshot on failure.

### `ContentExtractor` (`src/browser_automation/content_extractor.py`)
Extracts movie data across two pages. From the listing page event card: title, movie URL, and screening datetime (parsed from Swedish assistive text like `"17 december 2026 19:00 till 21:00"`). Then navigates to the movie sub-page to extract location and booking URL, which only appear there. Returns a `MovieData` dataclass. Navigation timeout on the sub-page is 45s with one retry.

### `DiscordNotifier` (`src/discord_notifier.py`)
Thin wrapper around `discord-webhook`. Loads `DISCORD_WEBHOOK_URL` from the environment via `python-dotenv`. Provides `send_message(str)` for plain-text error alerts and `send_embed(DiscordEmbed)` for rich structured notifications.

### `WebChecker` (`src/checker.py`)
The original HTTP-based scraper, retained for reference. Uses `aiohttp` for async HTTP and `BeautifulSoup`/`lxml` for HTML parsing. Required two HTTP requests per run: one to the listing page and one to the individual movie sub-page. No longer the active code path; `main.py` now uses `BrowserWebChecker`.

### `debug_page.py` (repo root)
A standalone Playwright script for ad-hoc debugging. Navigates to the target URL, prints page title, body text, and links. Not part of the application; not imported anywhere.
