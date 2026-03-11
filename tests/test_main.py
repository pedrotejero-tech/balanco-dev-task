"""Tests for src.main — CLI arg parsing and main entry point."""

from unittest.mock import patch, MagicMock

from src.main import parse_args, main


class TestParseArgs:
    """Tests for CLI argument parsing."""

    def test_defaults(self) -> None:
        """Default arguments are applied when none are provided."""
        args = parse_args([])
        assert args.region is None
        assert args.sort_by == "popularity.desc"
        assert args.date_from is None
        assert args.date_to is None
        assert args.vote_count_min is None
        assert args.top_n == 10
        assert args.sheet_range == "Sheet1!A1"

    def test_custom_args(self) -> None:
        """Custom arguments are parsed correctly."""
        args = parse_args([
            "--region", "US",
            "--sort-by", "vote_average.desc",
            "--date-from", "2024-01-01",
            "--date-to", "2024-12-31",
            "--vote-count-min", "50",
            "--top-n", "5",
            "--sheet-range", "Movies!A1",
        ])
        assert args.region == "US"
        assert args.sort_by == "vote_average.desc"
        assert args.date_from == "2024-01-01"
        assert args.date_to == "2024-12-31"
        assert args.vote_count_min == 50
        assert args.top_n == 5
        assert args.sheet_range == "Movies!A1"


class TestMain:
    """Tests for the main() entry point."""

    @patch("src.main.MovieService")
    @patch("src.main.SheetsClient")
    @patch("src.main.TMDBClient")
    @patch("src.main.get_settings")
    @patch("src.main.parse_args")
    def test_main_wiring(
        self,
        mock_parse_args: MagicMock,
        mock_get_settings: MagicMock,
        mock_tmdb_cls: MagicMock,
        mock_sheets_cls: MagicMock,
        mock_service_cls: MagicMock,
    ) -> None:
        """main() wires settings, clients, and service together."""
        mock_parse_args.return_value = parse_args([])
        mock_settings = MagicMock()
        mock_settings.tmdb_api_key = "key"
        mock_settings.tmdb_region = "SE"
        mock_settings.google_sheets_credentials_path = "/tmp/creds.json"
        mock_settings.google_sheet_id = "sheet-id"
        mock_settings.google_oauth_token_path = "token.json"
        mock_get_settings.return_value = mock_settings

        main()

        mock_tmdb_cls.assert_called_once_with(api_key="key")
        mock_sheets_cls.assert_called_once_with(
            credentials_path="/tmp/creds.json",
            sheet_id="sheet-id",
            token_path="token.json",
        )
        mock_service_cls.return_value.run.assert_called_once()
