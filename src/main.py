"""Entry point for the pipeline."""

import argparse
import logging
import sys
from datetime import date

from src.clients.sheets_client import SheetsClient
from src.clients.tmdb_client import TMDBClient
from src.config import SearchParams, get_settings, Settings
from src.services.movie_service import MovieService

logger: logging.Logger = logging.getLogger(__name__)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        argv: Argument list (defaults to sys.argv[1:]).

    Returns:
        Parsed namespace.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description="Fetch top movies from TMDB and write to Google Sheets.",
    )
    parser.add_argument(
        "--region",
        type=str,
        default=None,
        help="ISO 3166-1 country code (default: from TMDB_REGION env var)",
    )
    parser.add_argument(
        "--sort-by",
        type=str,
        default="popularity.desc",
        help="TMDB sort field (default: popularity.desc)",
    )
    parser.add_argument(
        "--date-from",
        type=str,
        default=None,
        help="Earliest release date (ISO format, e.g. 2024-01-01)",
    )
    parser.add_argument(
        "--date-to",
        type=str,
        default=None,
        help="Latest release date (ISO format, e.g. 2024-12-31)",
    )
    parser.add_argument(
        "--vote-count-min",
        type=int,
        default=None,
        help="Minimum vote count filter",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=10,
        help="Number of movies to fetch (default: 10)",
    )
    parser.add_argument(
        "--sheet-range",
        type=str,
        default="Sheet1!A1",
        help="Target range in the spreadsheet (default: Sheet1!A1)",
    )
    return parser.parse_args(argv)


def main() -> None:
    """Run the TMDB-to-Sheets pipeline."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    try:
        args: argparse.Namespace = parse_args()
        settings: Settings = get_settings()

        region: str = args.region or settings.tmdb_region
        search_params: SearchParams = SearchParams(
            region=region,
            sort_by=args.sort_by,
            primary_release_date_gte=(
                date.fromisoformat(args.date_from) if args.date_from else None
            ),
            primary_release_date_lte=(
                date.fromisoformat(args.date_to) if args.date_to else None
            ),
            vote_count_gte=args.vote_count_min,
            top_n=args.top_n,
        )

        tmdb_client: TMDBClient = TMDBClient(api_key=settings.tmdb_api_key)
        sheets_client: SheetsClient = SheetsClient(
            credentials_path=settings.google_sheets_credentials_path,
            sheet_id=settings.google_sheet_id,
            token_path=settings.google_oauth_token_path,
        )
        service: MovieService = MovieService(tmdb_client, sheets_client)
        service.run(search_params, sheet_range=args.sheet_range)
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        sys.exit(130)
    except Exception:
        logger.exception("Pipeline failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
