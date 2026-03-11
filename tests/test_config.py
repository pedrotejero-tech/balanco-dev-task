"""Tests for src.config — Settings and SearchParams."""

from datetime import date

import pytest
from pydantic import ValidationError

from src.config import SearchParams, Settings


class TestSettings:
    """Tests for the Settings model."""

    def test_settings_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Settings loads values from environment variables."""
        monkeypatch.setenv("TMDB_API_KEY", "test-key")
        monkeypatch.setenv("TMDB_REGION", "US")
        monkeypatch.setenv("GOOGLE_SHEETS_CREDENTIALS_PATH", "/tmp/creds.json")
        monkeypatch.setenv("GOOGLE_SHEET_ID", "sheet-123")

        settings = Settings()

        assert settings.tmdb_api_key == "test-key"
        assert settings.tmdb_region == "US"
        assert settings.google_sheets_credentials_path == "/tmp/creds.json"
        assert settings.google_sheet_id == "sheet-123"

    def test_settings_default_region(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """TMDB_REGION defaults to SE."""
        monkeypatch.setenv("TMDB_API_KEY", "k")
        monkeypatch.setenv("GOOGLE_SHEETS_CREDENTIALS_PATH", "/tmp/c.json")
        monkeypatch.setenv("GOOGLE_SHEET_ID", "s")
        monkeypatch.delenv("TMDB_REGION", raising=False)

        settings = Settings()

        assert settings.tmdb_region == "SE"


class TestSearchParams:
    """Tests for the SearchParams model."""

    def test_defaults(self) -> None:
        """SearchParams has sensible defaults."""
        params = SearchParams()
        assert params.region == "SE"
        assert params.sort_by == "popularity.desc"
        assert params.top_n == 10
        assert params.primary_release_date_gte is None

    def test_valid_sort_by_values(self) -> None:
        """All known sort_by values are accepted."""
        for value in ["popularity.desc", "vote_average.asc", "revenue.desc"]:
            params = SearchParams(sort_by=value)
            assert params.sort_by == value

    def test_invalid_sort_by_raises(self) -> None:
        """Unknown sort_by values are rejected."""
        with pytest.raises(ValidationError, match="Invalid sort_by"):
            SearchParams(sort_by="invalid.value")

    def test_valid_date_range(self) -> None:
        """Valid date range is accepted."""
        params = SearchParams(
            primary_release_date_gte=date(2024, 1, 1),
            primary_release_date_lte=date(2024, 12, 31),
        )
        assert params.primary_release_date_gte == date(2024, 1, 1)

    def test_invalid_date_range_raises(self) -> None:
        """date_gte > date_lte is rejected."""
        with pytest.raises(ValidationError, match="primary_release_date_gte must be"):
            SearchParams(
                primary_release_date_gte=date(2024, 12, 31),
                primary_release_date_lte=date(2024, 1, 1),
            )

    def test_single_date_allowed(self) -> None:
        """Only one date boundary can be provided without error."""
        params = SearchParams(primary_release_date_gte=date(2024, 1, 1))
        assert params.primary_release_date_lte is None
