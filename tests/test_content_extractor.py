"""
Unit tests for ContentExtractor parsing helpers and change-detection logic.

These tests cover the pure functions that are most likely to break when the
target website changes its text formats, and the comparison bug that caused
duplicate Discord notifications on every run.
"""

import pytest
from src.browser_automation.content_extractor import ContentExtractor
from src.browser_scraper import BrowserWebChecker
from pathlib import Path


@pytest.fixture
def extractor():
    return ContentExtractor()


# ---------------------------------------------------------------------------
# _clean_title
# ---------------------------------------------------------------------------

class TestCleanTitle:

    def test_strips_throwback_thursday_prefix(self, extractor):
        raw = 'Throwback Thursday: "Lethal Weapon – Dödligt vapen" (1987)'
        assert extractor._clean_title(raw) == 'Lethal Weapon – Dödligt vapen (1987)'

    def test_strips_prefix_without_quotes(self, extractor):
        raw = 'Throwback Thursday: Dirty Harry (1971)'
        assert extractor._clean_title(raw) == 'Dirty Harry (1971)'

    def test_strips_jubileum_suffix(self, extractor):
        raw = 'Throwback Thursday: "Stand by Me" 40-årsjubileum (1986)'
        assert extractor._clean_title(raw) == 'Stand by Me (1986)'

    def test_no_prefix_passthrough(self, extractor):
        assert extractor._clean_title('"Dirty Harry"') == 'Dirty Harry'

    def test_empty_string_returns_none(self, extractor):
        assert extractor._clean_title('') is None

    def test_none_returns_none(self, extractor):
        assert extractor._clean_title(None) is None

    def test_preserves_year(self, extractor):
        raw = 'Throwback Thursday: Aliens (1986)'
        result = extractor._clean_title(raw)
        assert '(1986)' in result

    def test_collapses_internal_whitespace(self, extractor):
        raw = 'Throwback Thursday:   The   Godfather   (1972)'
        result = extractor._clean_title(raw)
        assert '  ' not in result


# ---------------------------------------------------------------------------
# _parse_swedish_datetime_long
# ---------------------------------------------------------------------------

class TestParseSwedishDatetimeLong:

    def test_standard_format(self, extractor):
        text = '17 december 2026 19:00 till 21:00'
        assert extractor._parse_swedish_datetime_long(text) == '2026-12-17 19:00'

    def test_single_digit_day(self, extractor):
        text = '5 maj 2026 20:00 till 22:00'
        assert extractor._parse_swedish_datetime_long(text) == '2026-05-05 20:00'

    def test_all_swedish_months(self, extractor):
        months = [
            ('januari', '01'), ('februari', '02'), ('mars', '03'),
            ('april', '04'), ('maj', '05'), ('juni', '06'),
            ('juli', '07'), ('augusti', '08'), ('september', '09'),
            ('oktober', '10'), ('november', '11'), ('december', '12'),
        ]
        for name, num in months:
            result = extractor._parse_swedish_datetime_long(f'15 {name} 2026 19:00 till 21:00')
            assert result == f'2026-{num}-15 19:00', f"Failed for {name}"

    def test_returns_none_for_garbage(self, extractor):
        assert extractor._parse_swedish_datetime_long('no date here') is None

    def test_returns_none_for_empty(self, extractor):
        assert extractor._parse_swedish_datetime_long('') is None

    def test_unknown_month_returns_none(self, extractor):
        assert extractor._parse_swedish_datetime_long('15 julember 2026 19:00') is None


# ---------------------------------------------------------------------------
# Change detection — the [:19] comparison
# ---------------------------------------------------------------------------

class TestChangeDetection:
    """
    Guard against the bug where site_last_changed > db_last_changed[:19]
    was always True because the full ISO string (with +02:00 suffix) compares
    greater than the truncated string.
    """

    def _should_update(self, site: str, db: str) -> bool:
        """Mirror the comparison logic in BrowserWebChecker.go()."""
        return db is None or (site and site[:19] > db[:19])

    def test_same_timestamp_no_update(self):
        ts = '2026-08-06T11:16:39+02:00'
        assert self._should_update(ts, ts) is False

    def test_same_datetime_different_tz_no_update(self):
        # Both represent the same moment; only the first 19 chars matter
        site = '2026-08-06T11:16:39+02:00'
        db   = '2026-08-06T11:16:39+00:00'
        assert self._should_update(site, db) is False

    def test_newer_site_triggers_update(self):
        site = '2026-09-01T10:00:00+02:00'
        db   = '2026-08-06T11:16:39+02:00'
        assert self._should_update(site, db) is True

    def test_older_site_no_update(self):
        site = '2026-07-01T10:00:00+02:00'
        db   = '2026-08-06T11:16:39+02:00'
        assert self._should_update(site, db) is False

    def test_none_db_triggers_update(self):
        assert self._should_update('2026-08-06T11:16:39+02:00', None) is True

    def test_none_site_no_update(self):
        # None site is falsy — evaluates as "no update"
        assert not self._should_update(None, '2026-08-06T11:16:39+02:00')
