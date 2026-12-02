# Codebase Information

## Project Identity

- **Name**: ThrowbackThursdayMonitor
- **Purpose**: Monitors Borås Bio Röda Kvarn's Throwback Thursday movie screenings page; sends a Discord notification when new screenings are posted
- **Target URL**: `https://www.boras.se/upplevaochgora/kulturochnoje/borasbiorodakvarn/throwbackthursday.4.706b03641584ebf5394d6c1a.html`
- **Language**: Python 3.8+
- **License**: MIT

## Repository Layout

```
ThrowbackThursdayMonitor/
├── src/
│   ├── main.py                      # Entry point
│   ├── browser_scraper.py           # BrowserWebChecker — primary orchestrator
│   ├── checker.py                   # WebChecker — legacy HTTP-based scraper (retained)
│   ├── discord_notifier.py          # Discord webhook wrapper
│   ├── models.py                    # Dataclass models
│   ├── __init__.py
│   └── browser_automation/
│       ├── browser_engine.py        # Playwright lifecycle management
│       ├── consent_handler.py       # Cookie consent dialog handler
│       ├── content_extractor.py     # DOM data extraction
│       └── __init__.py
├── tests/
│   ├── test_checker.py              # Unit tests for legacy WebChecker
│   ├── test_discord_notfiier.py     # Unit tests for DiscordNotifier
│   ├── test_browser_automation.py   # Unit + property-based tests for browser stack
│   ├── test_integration.py          # Integration tests (requires network/browser)
│   └── __init__.py
├── debug_page.py                    # Ad-hoc Playwright debug script
├── requirements.txt
├── pytest.ini
├── .env.example
└── ReadMe.md
```

## Technology Stack

| Layer | Technology |
|---|---|
| Browser automation | Playwright (Chromium) |
| Legacy HTTP scraping | aiohttp + BeautifulSoup / lxml |
| Discord notifications | discord-webhook |
| Data persistence | JSON file (`src/db.json`) |
| Async runtime | asyncio |
| Testing | pytest + pytest-asyncio + hypothesis |
| Config | python-dotenv |

## Key Dependencies

| Package | Version | Role |
|---|---|---|
| playwright | 1.58.0 | Headless browser automation |
| aiohttp | 24.1.0 | Async HTTP client (legacy scraper) |
| beautifulsoup4 | 4.12.3 | HTML parsing (legacy scraper) |
| lxml | 5.3.0 | HTML parser backend |
| discord-webhook | 1.3.0 | Discord webhook client |
| aiofiles | 24.1.0 | Async file I/O for db.json |
| python-dateutil | 2.9.0 | ISO 8601 date parsing |
| hypothesis | 6.112.5 | Property-based testing |
| python-dotenv | 1.0.1 | `.env` loading |

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `DISCORD_WEBHOOK_URL` | **Yes** | Webhook URL for new screening notifications |
| `DISCORD_BOT_TOKEN` | No | Bot token for bulk-deleting channel messages |
| `HEADLESS_BROWSER` | No | `false` to show browser window (default: `true`) |
| `CHECK_INTERVAL` | No | Informational; not consumed by the script |
| `LOG_LEVEL` | No | Python log level (default: `INFO`) |

## State Storage

The script writes `src/db.json` to track the last-seen page state:

```json
{
  "last_changed_date": "2025-02-04T10:30:00+01:00",
  "latest_movie_data": {
    "title": "Dirty Harry",
    "screening_datetime": "2026-02-26 19:00",
    "location": "Borås Bio Röda Kvarn",
    "booking_url": "https://bio.se/...",
    "movie_url": "https://www.boras.se/..."
  }
}
```

## Test Configuration

`pytest.ini` sets:
- `pythonpath = src` — allows `from checker import ...` without package prefixes
- `asyncio_mode = auto` — all async test functions run automatically
- `hypothesis max_examples = 100`, `deadline = 5000`

## Scraper Architecture (Two Implementations)

The repo contains two parallel scrapers:

1. **`BrowserWebChecker`** (`browser_scraper.py`) — current default. Uses Playwright to handle JavaScript rendering and cookie consent. Extracts title, datetime, and movie URL from the listing page, then navigates to the movie sub-page to retrieve the booking URL and location.
2. **`WebChecker`** (`checker.py`) — original HTTP-based scraper using aiohttp + BeautifulSoup. Navigates to the listing page *and* each movie sub-page. Retained for reference and backwards compatibility; `BrowserWebChecker` exports a `WebChecker` alias.
