"""Movie service — business logic and data transformation."""

import logging
from typing import Any

from src.clients.sheets_client import SheetsClient
from src.clients.tmdb_client import TMDBClient
from src.config import SearchParams
from src.models.movie import Movie, TMDBDiscoverResponse

logger: logging.Logger = logging.getLogger(__name__)


class MovieService:
    """Orchestrates fetching movies from TMDB and writing them to Sheets."""

    def __init__(
        self, tmdb_client: TMDBClient, sheets_client: SheetsClient
    ) -> None:
        """Initialise with injected client dependencies.

        Args:
            tmdb_client: TMDB API client instance.
            sheets_client: Google Sheets API client instance.
        """
        self._tmdb_client: TMDBClient = tmdb_client
        self._sheets_client: SheetsClient = sheets_client

    def fetch_top_movies(self, params: SearchParams) -> list[Movie]:
        """Fetch top movies from TMDB according to the given search params.

        Args:
            params: Search configuration (region, sort, dates, etc.).

        Returns:
            List of Movie models, sliced to ``params.top_n``.
        """
        query: dict[str, Any] = {
            "region": params.region,
            "sort_by": params.sort_by,
        }
        if params.primary_release_date_gte is not None:
            query["primary_release_date.gte"] = (
                params.primary_release_date_gte.isoformat()
            )
        if params.primary_release_date_lte is not None:
            query["primary_release_date.lte"] = (
                params.primary_release_date_lte.isoformat()
            )
        if params.vote_count_gte is not None:
            query["vote_count.gte"] = params.vote_count_gte

        raw: dict[str, Any] = self._tmdb_client.discover_movies(query)
        response: TMDBDiscoverResponse = TMDBDiscoverResponse(**raw)
        movies: list[Movie] = response.results[: params.top_n]
        logger.info(
            "Fetched %d movies (total available: %d)",
            len(movies),
            response.total_results,
        )
        return movies

    @staticmethod
    def prepare_sheet_data(
        movies: list[Movie],
    ) -> list[list[str | int | float]]:
        """Convert a list of movies into rows suitable for Google Sheets.

        Args:
            movies: Validated Movie models.

        Returns:
            2-D list with a header row followed by data rows.
        """
        header: list[str] = [
            "Rank",
            "Title",
            "Original Title",
            "Release Date",
            "Popularity",
            "Vote Average",
            "Vote Count",
            "Overview",
            "TMDB URL",
        ]
        rows: list[list[str | int | float]] = [header]
        for rank, movie in enumerate(movies, start=1):
            rows.append(
                [
                    rank,
                    movie.title,
                    movie.original_title,
                    movie.release_date.isoformat() if movie.release_date else "",
                    movie.popularity,
                    movie.vote_average,
                    movie.vote_count,
                    movie.overview,
                    movie.tmdb_url,
                ]
            )
        return rows

    def run(
        self, params: SearchParams, sheet_range: str = "Sheet1!A1"
    ) -> None:
        """Execute the full pipeline: fetch → prepare → clear → write.

        Args:
            params: Search configuration.
            sheet_range: A1 notation target range in the spreadsheet.
        """
        logger.info("Starting pipeline with params: %s", params.model_dump())
        movies: list[Movie] = self.fetch_top_movies(params)
        sheet_data: list[list[str | int | float]] = self.prepare_sheet_data(
            movies
        )
        self._sheets_client.clear_range(sheet_range)
        self._sheets_client.write_rows(sheet_range, sheet_data)
        logger.info(
            "Pipeline complete — wrote %d movie rows to %s",
            len(movies),
            sheet_range,
        )
