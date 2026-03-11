"""Application configuration — settings from .env and runtime search parameters."""

from datetime import date
from functools import lru_cache
from typing import Self

from pydantic import BaseModel, model_validator, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


VALID_SORT_VALUES = frozenset(
    {
        "popularity.asc",
        "popularity.desc",
        "revenue.asc",
        "revenue.desc",
        "primary_release_date.asc",
        "primary_release_date.desc",
        "vote_average.asc",
        "vote_average.desc",
        "vote_count.asc",
        "vote_count.desc",
    }
)


class Settings(BaseSettings):
    """Loads secrets and defaults from environment variables / .env file."""

    tmdb_api_key: str
    tmdb_region: str = "SE"
    google_sheets_credentials_path: str
    google_sheet_id: str
    google_oauth_token_path: str = "token.json"

    model_config = SettingsConfigDict(env_file=".env")


class SearchParams(BaseModel):
    """Runtime search configuration passed through the pipeline."""

    region: str = "SE"
    sort_by: str = "popularity.desc"
    primary_release_date_gte: date | None = None
    primary_release_date_lte: date | None = None
    vote_count_gte: int | None = None
    top_n: int = 10

    @field_validator("sort_by")
    @classmethod
    def validate_sort_by(cls, v: str) -> str:
        """Ensure sort_by is a known TMDB discover sort value."""
        if v not in VALID_SORT_VALUES:
            raise ValueError(
                f"Invalid sort_by value '{v}'. Must be one of: {sorted(VALID_SORT_VALUES)}"
            )
        return v

    @model_validator(mode="after")
    def validate_date_range(self) -> Self:
        """Ensure date_gte <= date_lte when both are provided."""
        if (
            self.primary_release_date_gte is not None
            and self.primary_release_date_lte is not None
            and self.primary_release_date_gte > self.primary_release_date_lte
        ):
            raise ValueError(
                "primary_release_date_gte must be <= primary_release_date_lte"
            )
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
