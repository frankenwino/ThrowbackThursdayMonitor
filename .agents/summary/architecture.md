# Architecture

## System Overview

ThrowbackThursdayMonitor is a single-purpose async Python script. It runs on demand (or via a cron/scheduler), checks whether the Borås cinema's Throwback Thursday page has changed since the last run, and posts a Discord notification when it has.

```mermaid
graph TB
    subgraph Entry["Entry Point"]
        MAIN["src/main.py<br/>asyncio.run(main())"]
    end

    subgraph Orchestrator["Orchestrator"]
        BWC["BrowserWebChecker<br/>browser_scraper.py"]
    end

    subgraph BrowserStack["Browser Automation (src/browser_automation/)"]
        BAE["BrowserAutomationEngine<br/>Playwright lifecycle"]
        CCH["CookieConsentHandler<br/>Dialog detection & click"]
        CE["ContentExtractor<br/>DOM data extraction"]
    end

    subgraph Persistence["Persistence"]
        DB["src/db.json<br/>last_changed_date + movie data"]
    end

    subgraph Notification["Notification"]
        DN["DiscordNotifier<br/>discord_notifier.py"]
        DISCORD["Discord Webhook"]
    end

    subgraph External["External"]
        WEB["boras.se<br/>Throwback Thursday page"]
    end

    MAIN --> BWC
    BWC --> BAE
    BWC --> CCH
    BWC --> CE
    BWC --> DB
    BWC --> DN
    BAE --> WEB
    DN --> DISCORD
```

## Execution Flow

```mermaid
sequenceDiagram
    participant M as main.py
    participant BWC as BrowserWebChecker
    participant BAE as BrowserAutomationEngine
    participant CCH as CookieConsentHandler
    participant CE as ContentExtractor
    participant DB as db.json
    participant DN as DiscordNotifier

    M->>BWC: await go()
    BWC->>BAE: initialize_browser()
    BWC->>BAE: create_context()
    BWC->>BAE: navigate_to_page(url)
    BAE-->>BWC: page
    BWC->>CCH: handle_consent(page)
    CCH-->>BWC: ConsentResult
    BWC->>CE: wait_for_content_load(page)
    BWC->>CE: extract_last_changed_date(page)
    CE-->>BWC: site_last_changed
    BWC->>DB: get_db_last_changed_date()
    DB-->>BWC: db_last_changed

    alt Content has changed
        BWC->>CE: extract_movie_data(page)
        Note over CE: extracts title, datetime, movie_url<br/>from listing page card
        CE->>BAE: navigate_to_page(movie_url)
        Note over CE: navigates to sub-page for<br/>location + booking_url
        CE-->>BWC: MovieData
        BWC->>DB: write_db_file(updated data)
        BWC->>DN: send_embed(embed)
        DN->>Discord: POST webhook
    else No change
        BWC->>BWC: log "Site has not changed"
    end

    BWC->>BAE: cleanup()
```

## Design Patterns

### Async throughout
All I/O — browser navigation, HTTP requests, file reads/writes — is async. `main.py` bootstraps with `asyncio.run(main())`.

### Async context manager
`BrowserAutomationEngine` implements `__aenter__` / `__aexit__` for use in `async with` blocks, with guaranteed cleanup in `finally` inside `BrowserWebChecker.go()`.

### Legacy compatibility alias
`browser_scraper.py` exports `WebChecker = BrowserWebChecker` so callers that import the original class name continue to work without change.

### Resource blocking for performance
`BrowserAutomationEngine` intercepts all Playwright requests and aborts images and fonts by default (`block_images=True`, `block_fonts=True` in `BrowserConfig`), reducing page load time for a data-extraction use case.

### Defensive data extraction
`ContentExtractor` tries multiple CSS selectors in priority order for each field (title, datetime, location, booking URL) and falls back gracefully when selectors fail. Missing fields are logged; notifications are only sent when all required fields are present.

### Two-page extraction
`ContentExtractor` extracts title, datetime, and movie URL from the main listing page event card, then navigates to the movie sub-page to retrieve location and booking URL (which only appear there). The last-changed date is captured before sub-page navigation so the `page` object's destination doesn't affect change detection.

## Error Handling Strategy

Errors inside `go()` are caught at the top level, formatted with the file path and exception type, and sent to Discord as plain text messages. This means operational errors surface in the same channel as notifications, without requiring log access.
