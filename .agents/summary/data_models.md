# Data Models

All models are Python `dataclass` instances defined in `src/models.py`.

## Model Hierarchy

```mermaid
classDiagram
    class MovieData {
        +title: Optional[str]
        +screening_datetime: Optional[str]
        +location: Optional[str]
        +booking_url: Optional[str]
        +movie_url: Optional[str]
        +extracted_at: Optional[datetime]
        +source_url: Optional[str]
    }

    class ConsentResult {
        +success: bool
        +method_used: Optional[str]
        +error_message: Optional[str]
        +screenshot_path: Optional[str]
        +dialog_detected: bool
        +timeout_occurred: bool
    }

    class ScrapingResult {
        +success: bool
        +movie_data: Optional[MovieData]
        +consent_result: Optional[ConsentResult]
        +extraction_errors: List[str]
        +performance_metrics: Dict[str, float]
        +browser_errors: List[str]
    }

    class BrowserConfig {
        +headless: bool = True
        +timeout_page_load: int = 30000
        +timeout_element_wait: int = 10000
        +user_agent: Optional[str]
        +viewport_width: int = 1920
        +viewport_height: int = 1080
        +block_images: bool = True
        +block_fonts: bool = True
        +enable_javascript: bool = True
    }

    class ExtractionConfig {
        +title_selectors: List[str]
        +datetime_selectors: List[str]
        +location_selectors: List[str]
        +booking_url_selectors: List[str]
        +max_extraction_retries: int = 3
        +extraction_timeout: int = 5000
        +screenshot_on_failure: bool = True
    }

    ScrapingResult --> MovieData
    ScrapingResult --> ConsentResult
```

## `MovieData`

Represents the data extracted from one Throwback Thursday listing.

| Field | Type | Notes |
|---|---|---|
| `title` | `Optional[str]` | Cleaned movie title (without "Throwback Thursday:" prefix or year) |
| `screening_datetime` | `Optional[str]` | Formatted `YYYY-MM-DD HH:MM`; field name kept for `db.json` compatibility |
| `location` | `Optional[str]` | Venue name, text following "Plats:" label |
| `booking_url` | `Optional[str]` | External ticket purchase URL |
| `movie_url` | `Optional[str]` | Canonical URL for the movie detail page |
| `extracted_at` | `Optional[datetime]` | Extraction timestamp (not persisted to `db.json`) |
| `source_url` | `Optional[str]` | URL of the page it was extracted from |

`BrowserWebChecker._to_legacy_format()` converts `MovieData` to the flat dict stored in `db.json`.

## `ConsentResult`

Returned by `CookieConsentHandler.handle_consent()`. Provides diagnostic information about the consent dialog interaction.

| Field | Type | Notes |
|---|---|---|
| `success` | `bool` | Whether a consent button was found and clicked |
| `method_used` | `Optional[str]` | The CSS selector that matched |
| `error_message` | `Optional[str]` | Exception message if handling failed |
| `screenshot_path` | `Optional[str]` | Path to debug screenshot if one was taken |
| `dialog_detected` | `bool` | Whether a consent dialog was visible at all |
| `timeout_occurred` | `bool` | Whether a Playwright timeout was hit |

## `ScrapingResult`

Aggregates the full output of a scrape run. Currently defined in `models.py` but not actively returned by `BrowserWebChecker.go()` — that method handles results inline. The model is available for future use or refactoring.

`__post_init__` initialises `extraction_errors`, `performance_metrics`, and `browser_errors` to empty collections if `None` is passed.

## `BrowserConfig`

Configuration for `BrowserAutomationEngine`. All fields have defaults suited for headless production use.

| Field | Default | Notes |
|---|---|---|
| `headless` | `True` | Set `False` for visual debugging |
| `timeout_page_load` | `30000` | Milliseconds; Playwright navigation timeout |
| `timeout_element_wait` | `10000` | Milliseconds; Playwright element wait timeout |
| `viewport_width` / `height` | `1920 × 1080` | — |
| `block_images` | `True` | Aborts image requests for speed |
| `block_fonts` | `True` | Aborts font requests for speed |
| `enable_javascript` | `True` | Required; target page is JS-rendered |

## `ExtractionConfig`

Configuration for `ContentExtractor`. Defines fallback selector lists per field. `__post_init__` populates default selectors if `None` is provided.

Default selectors include both generic patterns (`h1`, `time[datetime]`) and site-specific Swedish patterns (`strong:has-text("Tid:")`, `strong:has-text("Plats:")`).

## Title Parsing Rules (`WebChecker`)

The legacy `WebChecker.get_movie_title()` applies three parsing strategies in order:

1. Title in double-quotes: `"Movie Title"` → `Movie Title`
2. `Throwback Thursday: Title (Year)` → `Title`
3. After `Throwback Thursday:` with optional year removal

`ContentExtractor._clean_title()` in the browser stack applies similar logic using the same regex patterns.

## Swedish Date Parsing (`ContentExtractor`)

`_parse_swedish_datetime()` and `_parse_swedish_date()` convert Swedish month names to English before passing to `dateutil.parser`. Months handled: `januari`, `februari`, `mars`, `april`, `maj`, `juni`, `juli`, `augusti`, `september`, `oktober`, `november`, `december`.
