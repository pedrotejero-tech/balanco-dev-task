"""Tests for src.models.movie — Movie and TMDBDiscoverResponse."""

from datetime import date

import pytest
from pydantic import ValidationError

from src.models.movie import Movie, TMDBDiscoverResponse


def _movie_data(**overrides: object) -> dict:
    """Return a valid movie dict with optional overrides."""
    base = {
        "id": 123,
        "title": "Test Movie",
        "original_title": "Original Test",
        "release_date": "2024-06-15",
        "popularity": 42.5,
        "vote_average": 7.2,
        "vote_count": 100,
        "genre_ids": [28, 12],
        "overview": "A test movie.",
        "poster_path": "/abc.jpg",
    }
    base.update(overrides)
    return base


class TestMovie:
    """Tests for the Movie model."""

    def test_valid_construction(self) -> None:
        """Movie is constructed correctly from valid data."""
        movie = Movie(**_movie_data())
        assert movie.id == 123
        assert movie.title == "Test Movie"
        assert movie.release_date == date(2024, 6, 15)
        assert movie.genre_ids == [28, 12]

    def test_tmdb_url(self) -> None:
        """tmdb_url computed field is correct."""
        movie = Movie(**_movie_data(id=456))
        assert movie.tmdb_url == "https://www.themoviedb.org/movie/456"

    def test_empty_release_date_becomes_none(self) -> None:
        """Empty string release_date is coerced to None."""
        movie = Movie(**_movie_data(release_date=""))
        assert movie.release_date is None

    def test_none_release_date(self) -> None:
        """None release_date is kept as None."""
        movie = Movie(**_movie_data(release_date=None))
        assert movie.release_date is None

    def test_none_poster_path(self) -> None:
        """poster_path can be None."""
        movie = Movie(**_movie_data(poster_path=None))
        assert movie.poster_path is None

    def test_invalid_data_raises(self) -> None:
        """Missing required fields raise ValidationError."""
        with pytest.raises(ValidationError):
            Movie(id=1, title="X")  # type: ignore[call-arg]


class TestTMDBDiscoverResponse:
    """Tests for the TMDBDiscoverResponse wrapper."""

    def test_parse_response(self) -> None:
        """TMDBDiscoverResponse parses a full response dict."""
        raw = {
            "page": 1,
            "results": [_movie_data(), _movie_data(id=456)],
            "total_pages": 5,
            "total_results": 100,
        }
        response = TMDBDiscoverResponse(**raw)
        assert response.page == 1
        assert len(response.results) == 2
        assert response.total_results == 100
        assert isinstance(response.results[0], Movie)

    def test_empty_results(self) -> None:
        """TMDBDiscoverResponse handles empty results list."""
        raw = {
            "page": 1,
            "results": [],
            "total_pages": 0,
            "total_results": 0,
        }
        response = TMDBDiscoverResponse(**raw)
        assert response.results == []
