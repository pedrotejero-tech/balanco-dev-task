"""Pydantic data model for a Movie."""

from datetime import date

from pydantic import BaseModel, computed_field, field_validator


class Movie(BaseModel):
    """A single movie from the TMDB discover endpoint."""

    id: int
    title: str
    original_title: str
    release_date: date | None
    popularity: float
    vote_average: float
    vote_count: int
    genre_ids: list[int]
    overview: str
    poster_path: str | None

    @field_validator("release_date", mode="before")
    @classmethod
    def parse_empty_release_date(cls, v: str | date | None) -> date | str | None:
        """Handle TMDB returning empty strings for missing release dates."""
        if v == "":
            return None
        return v

    @computed_field  # type: ignore[prop-decorator]
    @property
    def tmdb_url(self) -> str:
        """Direct link to the movie on TMDB."""
        return f"https://www.themoviedb.org/movie/{self.id}"


class TMDBDiscoverResponse(BaseModel):
    """Wrapper for the TMDB /discover/movie JSON response."""

    page: int
    results: list[Movie]
    total_pages: int
    total_results: int
