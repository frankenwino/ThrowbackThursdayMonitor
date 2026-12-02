"""
Core data models for the browser automation scraper.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List


@dataclass
class MovieData:
    """Movie information extracted from the webpage."""
    title: Optional[str] = None
    screening_datetime: Optional[str] = None  # Keep field name for db.json compatibility
    location: Optional[str] = None
    booking_url: Optional[str] = None
    movie_url: Optional[str] = None
    extracted_at: Optional[datetime] = None
    source_url: Optional[str] = None


@dataclass
class ConsentResult:
    """Result of cookie consent dialog handling."""
    success: bool
    method_used: Optional[str] = None
    error_message: Optional[str] = None
    screenshot_path: Optional[str] = None
    dialog_detected: bool = False
    timeout_occurred: bool = False


@dataclass
class BrowserConfig:
    """Configuration for the browser automation engine."""
    headless: bool = True
    timeout_page_load: int = 45000   # milliseconds
    timeout_element_wait: int = 10000  # milliseconds
    user_agent: Optional[str] = None
    viewport_width: int = 1920
    viewport_height: int = 1080
    block_images: bool = True
    block_fonts: bool = True
    enable_javascript: bool = True
