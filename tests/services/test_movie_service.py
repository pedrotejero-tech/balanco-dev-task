"""Tests for src.services.movie_service — MovieService."""

from unittest.mock import MagicMock
from typing import Any

from src.config import SearchParams
from src.models.movie import Movie
from src.services.movie_service import MovieService


def _raw_movie(id: int = 1, title: str = "Film") -> dict[str, Any]:
    """Return a raw TMDB movie dict."""
    return {
        "id": id,
        "title": title,
        "original_title": title,
        "release_date": "2024-06-15",
        "popularity": 50.0,
        "vote_average": 7.0,
        "vote_count": 200,
        "genre_ids": [28],
        "overview": "Overview text.",
        "poster_path": "/poster.jpg",
    }


def _raw_discover_response(
    movies: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Return a raw TMDB discover response."""
    results = movies or [_raw_movie()]
    return {
        "page": 1,
        "results": results,
        "total_pages": 1,
        "total_results": len(results),
    }


class TestMovieService:
    """Tests for the MovieService."""

    def test_fetch_top_movies(self) -> None:
        """fetch_top_movies returns validated Movie models."""
        tmdb = MagicMock()
        sheets = MagicMock()
        tmdb.discover_movies.return_value = _raw_discover_response(
            [_raw_movie(id=1), _raw_movie(id=2), _raw_movie(id=3)]
        )

        service = MovieService(tmdb, sheets)
        params = SearchParams(top_n=2)
        movies = service.fetch_top_movies(params)

        assert len(movies) == 2
        assert all(isinstance(m, Movie) for m in movies)
        assert movies[0].id == 1
        assert movies[1].id == 2

    def test_fetch_top_movies_includes_optional_params(self) -> None:
        """Optional params are included in the TMDB query."""
        tmdb = MagicMock()
        sheets = MagicMock()
        tmdb.discover_movies.return_value = _raw_discover_response()

        service = MovieService(tmdb, sheets)
        from datetime import date

        params = SearchParams(
            region="US",
            sort_by="vote_average.desc",
            primary_release_date_gte=date(2024, 1, 1),
            vote_count_gte=100,
        )
        service.fetch_top_movies(params)

        call_args = tmdb.discover_movies.call_args[0][0]
        assert call_args["region"] == "US"
        assert call_args["sort_by"] == "vote_average.desc"
        assert call_args["primary_release_date.gte"] == "2024-01-01"
        assert call_args["vote_count.gte"] == 100

    def test_prepare_sheet_data(self) -> None:
        """prepare_sheet_data returns header + data rows."""
        movies = [Movie(**_raw_movie(id=1, title="A")), Movie(**_raw_movie(id=2, title="B"))]
        rows = MovieService.prepare_sheet_data(movies)

        assert rows[0][0] == "Rank"
        assert len(rows) == 3  # header + 2 data rows
        assert rows[1][0] == 1
        assert rows[1][1] == "A"
        assert rows[2][0] == 2
        assert rows[2][1] == "B"
        assert rows[1][-1] == "https://www.themoviedb.org/movie/1"

    def test_run_orchestration(self) -> None:
        """run calls fetch → prepare → clear → write in order."""
        tmdb = MagicMock()
        sheets = MagicMock()
        tmdb.discover_movies.return_value = _raw_discover_response()

        service = MovieService(tmdb, sheets)
        service.run(SearchParams(top_n=1), sheet_range="Sheet1!A1")

        tmdb.discover_movies.assert_called_once()
        sheets.clear_range.assert_called_once_with("Sheet1!A1")
        sheets.write_rows.assert_called_once()
        write_args = sheets.write_rows.call_args
        assert write_args[0][0] == "Sheet1!A1"
        assert len(write_args[0][1]) == 2  # header + 1 movie row
