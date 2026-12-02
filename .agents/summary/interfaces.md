# Interfaces

## Public API Surface

This is a standalone script, not a library. The interfaces below are the internal contracts between components.

## Entry Point

```python
# src/main.py
async def main() -> None
```
Instantiates `BrowserWebChecker` with the hardcoded target URL and `src/db.json`, then calls `await web_checker.go()`. Invoked via `asyncio.run(main())`.

The URL and db path are defined as constants inside `main()` — there is no CLI argument parsing.

## `BrowserWebChecker` Public Interface

```python
class BrowserWebChecker:
    def __init__(self, url: str, db_file_path: Path, headless: bool = True) -> None

    async def go(self) -> None
    # Main entry point. Runs the full cycle; never raises (catches all exceptions and reports to Discord).

    async def get_db_last_changed_date(self) -> Optional[str]
    async def open_db_file(self) -> Dict[str, Any]
    async def write_db_file(self, data: Dict[str, Any]) -> None
    def generate_embed(self, movie_title, screening_datetime, screening_location, movie_url, booking_url) -> DiscordEmbed
```

## `BrowserAutomationEngine` Public Interface

```python
class BrowserAutomationEngine:
    def __init__(self, config: Optional[BrowserConfig] = None) -> None

    async def initialize_browser(self) -> Browser
    async def create_context(self) -> BrowserContext
    async def navigate_to_page(self, url: str) -> Page
    # Raises RuntimeError on HTTP 4xx/5xx or navigation failure

    async def cleanup(self) -> None

    # Async context manager
    async def __aenter__(self) -> BrowserAutomationEngine
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None

    @property
    def is_initialized(self) -> bool

    def get_performance_metrics(self) -> Dict[str, Any]
```

## `CookieConsentHandler` Public Interface

```python
class CookieConsentHandler:
    CONSENT_SELECTORS: List[str]  # Prioritised list of CSS selectors

    async def detect_consent_dialog(self, page: Page) -> bool
    async def handle_consent(self, page: Page) -> ConsentResult
    async def wait_for_consent_completion(self, page: Page) -> None
```

## `ContentExtractor` Public Interface

```python
class ContentExtractor:
    async def wait_for_content_load(self, page: Page) -> None
    async def extract_movie_data(self, page: Page) -> MovieData
    async def extract_last_changed_date(self, page: Page) -> Optional[str]
```

## `DiscordNotifier` Public Interface

```python
class DiscordNotifier:
    def __init__(self) -> None  # Reads DISCORD_WEBHOOK_URL from env

    def send_message(self, message: str) -> None
    def send_embed(self, embed: DiscordEmbed) -> None
    # Prints success/failure status code to stdout
```

## External Integrations

### Borås.se target page
- **Type**: Public HTTP/S website
- **Access**: Playwright Chromium navigates to the hardcoded URL
- **Response format**: JavaScript-rendered HTML; contains a `sv-font-uppdaterad-info-ny` element with a `<time datetime="...">` for change detection, and movie listing elements

### Discord Webhook
- **Type**: REST HTTP POST
- **Endpoint**: `DISCORD_WEBHOOK_URL` from environment
- **Payload**: Either a plain `content` string (errors) or a `DiscordEmbed` object (new screening notifications)
- **Library**: `discord-webhook 1.3.1`

## Data Flow Across Interfaces

```mermaid
sequenceDiagram
    participant BAE as BrowserAutomationEngine
    participant CCH as CookieConsentHandler
    participant CE as ContentExtractor
    participant BWC as BrowserWebChecker

    BAE-->>BWC: Page (Playwright)
    BWC->>CCH: handle_consent(page) → ConsentResult
    BWC->>CE: extract_last_changed_date(page) → str
    BWC->>CE: extract_movie_data(page) → MovieData
    BWC->>BWC: _to_legacy_format(MovieData) → dict
    BWC->>BWC: write_db_file(dict)
    BWC->>BWC: generate_embed(...) → DiscordEmbed
```

## `db.json` Schema

The persistence file is written and read by `BrowserWebChecker`. It is not versioned; there is no migration logic.

```json
{
  "last_changed_date": "<ISO 8601 string, first 19 chars compared>",
  "latest_movie_data": {
    "title": "<string>",
    "screening_datetime": "<YYYY-MM-DD HH:MM string>",
    "location": "<string>",
    "booking_url": "<URL string>",
    "movie_url": "<URL string>"
  }
}
```
