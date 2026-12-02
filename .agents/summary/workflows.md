# Workflows

## Primary Workflow: Check for New Screenings

This is the only workflow the script performs on each run.

```mermaid
flowchart TD
    START([Run: python src/main.py]) --> INIT[Instantiate BrowserWebChecker]
    INIT --> LAUNCH[Launch Playwright Chromium]
    LAUNCH --> CONTEXT[Create browser context\nblock images + fonts]
    CONTEXT --> NAV[Navigate to boras.se listing page\nwait_until=domcontentloaded]
    NAV --> CONSENT{Cookie consent\ndialog present?}
    CONSENT -->|Yes| CLICK[Click accept button\nusing CONSENT_SELECTORS list]
    CONSENT -->|No| WAIT
    CLICK --> WAIT[Wait for content load\ncontent_extractor.wait_for_content_load]
    WAIT --> SITE_DATE[Extract site last_changed_date\nfrom sv-font-uppdaterad-info-ny time element]
    SITE_DATE --> DB_DATE[Read db_last_changed_date\nfrom src/db.json]
    DB_DATE --> COMPARE{site_date > db_date\nor db empty?}
    COMPARE -->|No change| LOG_NO[Print: Site has not changed]
    COMPARE -->|Changed| EXTRACT[Extract movie data\ntitle, datetime, location,\nbooking_url, movie_url]
    EXTRACT --> PERSIST[Write updated data to db.json\nlast_changed_date + latest_movie_data]
    PERSIST --> COMPLETE{All required fields\npresent?}
    COMPLETE -->|Yes| EMBED[Generate Discord embed\nand send via webhook]
    COMPLETE -->|No| WARN[Log warning\nskip notification]
    EMBED --> CLEANUP[Cleanup: close context,\nbrowser, playwright]
    WARN --> CLEANUP
    LOG_NO --> CLEANUP
    CLEANUP --> END([Done])

    ERR([Exception in go]) --> ERROR_MSG[Format error message\nwith file path + type]
    ERROR_MSG --> DISCORD_ERR[Send plain text message\nto Discord]
    DISCORD_ERR --> CLEANUP
```

## Change Detection Logic

```mermaid
flowchart LR
    A["site_last_changed (str)"] --> C{Compare}
    B["db_last_changed (str)"] --> C
    C -->|"db is None"| UPDATE[Treat as changed]
    C -->|"site[:19] > db[:19]"| UPDATE
    C -->|"site[:19] <= db[:19]"| SKIP[No action]
```

The comparison is a string prefix comparison on the first 19 characters of the ISO 8601 date strings (the `YYYY-MM-DDTHH:MM:SS` portion), which avoids timezone suffix differences.

## Cookie Consent Handling Workflow

```mermaid
flowchart TD
    H[handle_consent called] --> DETECT[detect_consent_dialog\ntry each selector with 2s timeout]
    DETECT -->|No dialog| SKIP[Return ConsentResult\nsuccess=False, dialog_detected=False]
    DETECT -->|Dialog found| TRY[Iterate CONSENT_SELECTORS\nin priority order]
    TRY --> CLICK_TRY[Try clicking selector\nwith short timeout]
    CLICK_TRY -->|Clicked| WAIT_CLOSE[wait_for_consent_completion\nwait for dialog to disappear]
    WAIT_CLOSE --> SUCCESS[Return ConsentResult\nsuccess=True, method_used=selector]
    CLICK_TRY -->|Timeout/Error| NEXT[Try next selector]
    NEXT --> TRY
    TRY -->|All selectors exhausted| SCREENSHOT[Take debug screenshot]
    SCREENSHOT --> FAIL[Return ConsentResult\nsuccess=False, error logged]
```

## Data Extraction Workflow

```mermaid
flowchart TD
    E[extract_movie_data called] --> TITLE[_extract_title_and_url\ntry h1, .sidrubrik selectors\nextract href for movie_url]
    TITLE --> CLEAN[_clean_title\nstrip Throwback Thursday prefix\nstrip year in parens]
    CLEAN --> DATETIME[_extract_screening_datetime\nfind time element or\nparse Swedish date text]
    DATETIME --> LOCATION[Extract location\ntext after Plats: label]
    LOCATION --> BOOKING[_extract_booking_url\nfind Köp biljett anchor]
    BOOKING --> RETURN[Return MovieData dataclass]
```

## Discord Notification Workflow

```mermaid
flowchart TD
    N[New screening detected] --> CHECK{All required fields\ntitle, screening_datetime,\nlocation, booking_url?}
    CHECK -->|Missing fields| WARN[Log warning with missing field names\nno notification sent]
    CHECK -->|Complete| EMBED[generate_embed\nDiscordEmbed with title, when, where,\ndetails link, booking link]
    EMBED --> SEND[DiscordNotifier.send_embed\nPOST to DISCORD_WEBHOOK_URL]
    SEND --> STATUS{HTTP 200?}
    STATUS -->|Yes| PRINT[Print: Message sent successfully]
    STATUS -->|No| PRINT_ERR[Print: status code + response text]
```

## Error Reporting Workflow

Any unhandled exception in `BrowserWebChecker.go()` triggers:
1. Format: `"An error occurred in src/browser_scraper.py:\n**ExceptionType**: message"`
2. Send to Discord as a plain text message via `DiscordNotifier.send_message()`
3. Browser cleanup runs in the `finally` block regardless

This means the same Discord channel receives both success notifications and error alerts.

## Scheduling

The script has no built-in scheduler. `CHECK_INTERVAL=3600` in `.env` is informational only. Run via cron, a task scheduler, or a container orchestrator to check periodically.
