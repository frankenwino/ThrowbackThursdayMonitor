"""
Content Extractor for the Throwback Thursday page.

Page structure (from live inspection, 2026):

LISTING PAGE (main URL):
  The next screening lives inside a JS-rendered events widget:
    <ul class="env-list env-cardholder-grid">
      <li class="env-list__item env-card">
        <a href="/upplevaochgora/.../throwbackthursday-movie.html" class="env-link env-card__body">
          <h3 class="... env-ui-text-subheading">Throwback Thursday: "Title" (Year)</h3>
          <span class="env-assistive-text">17 december 2026 19:00 till 21:00</span>
          ...
        </a>
      </li>
    </ul>

  The last-changed date is in:
    <div class="sv-font-uppdaterad-info-ny">
      <time datetime="2026-08-06T11:16:39+02:00">...</time>
    </div>

  NOTE: There is NO booking URL on the listing page.

MOVIE SUB-PAGE (linked from the card):
  <strong>Tid:</strong> <time datetime="2026-12-17T19:00:00+01:00">...</time>
  <strong>Plats: </strong><a href="...">Borås Bio Röda Kvarn</a>
  <a href="https://bio.se/...">Köp biljett</a>
"""

import logging
import re
from typing import Optional, Tuple
from datetime import datetime

from playwright.async_api import Page, TimeoutError as PlaywrightTimeoutError

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import MovieData


logger = logging.getLogger(__name__)

SWEDISH_MONTHS = {
    'januari': '01', 'februari': '02', 'mars': '03', 'april': '04',
    'maj': '05', 'juni': '06', 'juli': '07', 'augusti': '08',
    'september': '09', 'oktober': '10', 'november': '11', 'december': '12',
}


class ContentExtractor:
    """
    Extracts movie data from the Throwback Thursday listing page and sub-page.

    Flow:
      1. From the listing page: get the first event card → title, movie_url, screening_datetime
      2. Navigate to the movie sub-page: get location and booking URL

    The listing page uses a JS-rendered events widget with stable semantic classes
    (env-list__item, env-card, env-ui-text-subheading, env-assistive-text).
    The booking URL is only present on the sub-page.
    """

    def __init__(self):
        pass

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def wait_for_content_load(self, page: Page) -> None:
        """Wait for the events widget card to appear in the DOM."""
        try:
            await page.wait_for_selector('.env-card', timeout=15000)
            logger.debug("Event card found — content loaded")
        except PlaywrightTimeoutError:
            logger.warning("Timed out waiting for .env-card; proceeding anyway")

    async def extract_movie_data(self, page: Page) -> MovieData:
        """
        Extract all movie data, navigating to the sub-page for booking URL and location.
        Returns a MovieData instance; unextractable fields are None.
        """
        logger.info("Extracting movie data...")

        movie_data = MovieData(
            extracted_at=datetime.now(),
            source_url=page.url,
        )

        # --- Step 1: listing page ---
        title, movie_url, screening_datetime = await self._extract_from_listing(page)
        movie_data.title = title
        movie_data.movie_url = movie_url
        movie_data.screening_datetime = screening_datetime

        # --- Step 2: sub-page for location + booking URL ---
        if movie_url:
            location, booking_url = await self._extract_from_subpage(page, movie_url)
            movie_data.location = location
            movie_data.booking_url = booking_url
        else:
            logger.warning("No movie URL found — cannot fetch sub-page for booking URL")

        logger.info(
            f"Extraction complete — title={movie_data.title!r}, "
            f"datetime={movie_data.screening_datetime!r}, "
            f"location={movie_data.location!r}, "
            f"booking={movie_data.booking_url!r}"
        )
        return movie_data

    async def extract_last_changed_date(self, page: Page) -> Optional[str]:
        """
        Return the datetime attribute from the first <time> inside
        .sv-font-uppdaterad-info-ny, or None.
        """
        try:
            el = await page.query_selector('.sv-font-uppdaterad-info-ny time[datetime]')
            if el:
                return await el.get_attribute('datetime')
        except Exception as e:
            logger.debug(f"Could not extract last-changed date: {e}")
        return None

    # ------------------------------------------------------------------
    # Listing page extraction
    # ------------------------------------------------------------------

    async def _extract_from_listing(
        self, page: Page
    ) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        """
        Extract title, movie_url, and screening_datetime from the first event card.

        The events widget renders cards as:
          <li class="env-list__item env-card">
            <a href="/path/to/movie" class="env-link env-card__body">
              <h3 class="... env-ui-text-subheading">Throwback Thursday: "Title" (Year)</h3>
              <span class="env-assistive-text">17 december 2026 19:00 till 21:00</span>
            </a>
          </li>
        """
        title = None
        movie_url = None
        screening_datetime = None

        try:
            # The first card in the events widget
            card = await page.query_selector('.env-list__item.env-card')
            if not card:
                # Fallback: any env-card
                card = await page.query_selector('.env-card')
            if not card:
                logger.error("No event card found on listing page")
                return title, movie_url, screening_datetime

            # Movie URL — the card body link
            link = await card.query_selector('a[href]')
            if link:
                href = await link.get_attribute('href')
                if href:
                    if href.startswith('/'):
                        base = 'https://www.boras.se'
                        movie_url = base + href
                    elif href.startswith('http'):
                        movie_url = href
                    logger.debug(f"Movie URL: {movie_url}")

            # Title — the subheading inside the card
            heading = await card.query_selector('.env-ui-text-subheading')
            if heading:
                raw = (await heading.text_content() or '').strip()
                title = self._clean_title(raw)
                logger.debug(f"Title: {title!r}")

            # Screening datetime — the assistive text span has the full text
            # e.g. "17 december 2026 19:00 till 21:00"
            assistive = await card.query_selector('.env-assistive-text')
            if assistive:
                text = (await assistive.text_content() or '').strip()
                screening_datetime = self._parse_swedish_datetime_long(text)
                logger.debug(f"Screening datetime from assistive text: {screening_datetime!r}")

        except Exception as e:
            logger.warning(f"Error extracting from listing page: {e}")

        return title, movie_url, screening_datetime

    # ------------------------------------------------------------------
    # Sub-page extraction
    # ------------------------------------------------------------------

    async def _extract_from_subpage(
        self, page: Page, movie_url: str
    ) -> Tuple[Optional[str], Optional[str]]:
        """
        Navigate to the movie sub-page and extract location and booking URL.

        Sub-page structure:
          <strong>Tid:</strong> <time datetime="2026-12-17T19:00:00+01:00">...</time>
          <strong>Plats: </strong><a href="...">Borås Bio Röda Kvarn</a>
          <a href="https://bio.se/...">Köp biljett</a>
        """
        location = None
        booking_url = None

        try:
            logger.info(f"Navigating to sub-page: {movie_url}")
            # Two attempts with a short pause between — boras.se can be slow
            for attempt in range(2):
                try:
                    await page.goto(movie_url, wait_until='domcontentloaded', timeout=45000)
                    break
                except PlaywrightTimeoutError:
                    if attempt == 0:
                        logger.warning("Sub-page load timed out, retrying...")
                        await page.wait_for_timeout(2000)
                    else:
                        raise

            # Location — text after "Plats:" label
            location_el = await page.query_selector('strong:has-text("Plats:")')
            if location_el:
                # Try sibling <a> first (location is now a link)
                next_a = await page.evaluate(
                    '(el) => el.nextElementSibling?.tagName === "A" ? el.nextElementSibling.textContent : null',
                    location_el
                )
                if next_a:
                    location = next_a.strip()
                else:
                    # Fall back to next text node
                    location = await page.evaluate(
                        '(el) => el.nextSibling?.textContent?.trim() || null',
                        location_el
                    )
            if not location:
                location = "Borås Bio Röda Kvarn"
            logger.debug(f"Location: {location!r}")

            # Booking URL — "Köp biljett" link
            booking_el = await page.query_selector('a:has-text("Köp biljett")')
            if booking_el:
                booking_url = await booking_el.get_attribute('href')
                logger.debug(f"Booking URL: {booking_url!r}")

        except Exception as e:
            logger.warning(f"Error extracting from sub-page {movie_url}: {e}")

        return location, booking_url

    # ------------------------------------------------------------------
    # Text parsing helpers
    # ------------------------------------------------------------------

    def _clean_title(self, raw: str) -> Optional[str]:
        """
        Convert raw card heading text to a plain movie title with year.

        Input examples:
          'Throwback Thursday: "Lethal Weapon – Dödligt vapen" (1987)'
          'Throwback Thursday: Dirty Harry (1971)'
        Output examples:
          'Lethal Weapon – Dödligt vapen (1987)'
          'Dirty Harry (1971)'
        """
        if not raw:
            return None

        text = re.sub(r'\s+', ' ', raw).strip()
        # Remove "Throwback Thursday: " prefix
        text = re.sub(r'^Throwback Thursday:\s*', '', text, flags=re.IGNORECASE).strip()
        # Remove anniversary suffixes like "40-årsjubileum"
        text = re.sub(r'\s+\d+-årsjubileum\b', '', text, flags=re.IGNORECASE).strip()
        # Strip surrounding quotes from the title part (before the year)
        text = re.sub(r'^"(.+)"(\s*\(\d{4}\))?$', lambda m: m.group(1) + (m.group(2) or ''), text).strip()

        return text or None

    def _parse_swedish_datetime_long(self, text: str) -> Optional[str]:
        """
        Parse the assistive text datetime: "17 december 2026 19:00 till 21:00"
        Returns "2026-12-17 19:00".
        """
        pattern = r'(\d{1,2})\s+([a-zåäö]+)\s+(\d{4})\s+(\d{1,2}):(\d{2})'
        match = re.search(pattern, text.lower())
        if not match:
            return None

        day, month_name, year, hour, minute = match.groups()
        month = SWEDISH_MONTHS.get(month_name)
        if not month:
            return None

        return f"{year}-{month}-{day.zfill(2)} {hour.zfill(2)}:{minute}"

    def _parse_swedish_date(self, text: str) -> Optional[str]:
        """
        Parse "19 december, 2025" → "2025-12-19T23:59:59".
        """
        pattern = r'(\d{1,2})\s+([a-zåäö]+),?\s+(\d{4})'
        match = re.search(pattern, text.lower())
        if not match:
            return None

        day, month_name, year = match.groups()
        month = SWEDISH_MONTHS.get(month_name)
        if not month:
            return None

        return f"{year}-{month}-{day.zfill(2)}T23:59:59"
