"""Tests for src.clients.sheets_client — SheetsClient."""

from unittest.mock import MagicMock, patch
from typing import Any

from src.clients.sheets_client import SheetsClient


def _build_mock_sheets_client() -> tuple[SheetsClient, MagicMock]:
    """Create a SheetsClient with a mocked Google Sheets service.

    Returns:
        Tuple of (client, mock_sheets_resource).
    """
    with patch(
        "src.clients.sheets_client._get_oauth_credentials"
    ) as mock_creds, patch("src.clients.sheets_client.build") as mock_build:
        mock_creds.return_value = MagicMock()
        mock_sheets: MagicMock = MagicMock()
        mock_build.return_value.spreadsheets.return_value = mock_sheets
        client = SheetsClient(
            credentials_path="/fake/client_secret.json", sheet_id="sheet-id"
        )
    return client, mock_sheets


class TestSheetsClient:
    """Tests for the SheetsClient."""

    def test_write_rows(self) -> None:
        """write_rows calls values().update().execute()."""
        client, mock_sheets = _build_mock_sheets_client()
        mock_update: MagicMock = mock_sheets.values.return_value.update
        mock_update.return_value.execute.return_value = {"updatedCells": 10}

        values: list[list[Any]] = [["A", "B"], [1, 2]]
        result: dict[str, Any] = client.write_rows("Sheet1!A1", values)

        assert result == {"updatedCells": 10}
        mock_update.assert_called_once()
        call_kwargs = mock_update.call_args
        assert call_kwargs.kwargs["spreadsheetId"] == "sheet-id"
        assert call_kwargs.kwargs["range"] == "Sheet1!A1"
        assert call_kwargs.kwargs["valueInputOption"] == "RAW"

    def test_clear_range(self) -> None:
        """clear_range calls values().clear().execute()."""
        client, mock_sheets = _build_mock_sheets_client()
        mock_clear: MagicMock = mock_sheets.values.return_value.clear
        mock_clear.return_value.execute.return_value = {}

        result: dict[str, Any] = client.clear_range("Sheet1!A1:Z100")

        assert result == {}
        mock_clear.assert_called_once()
        call_kwargs = mock_clear.call_args
        assert call_kwargs.kwargs["spreadsheetId"] == "sheet-id"
        assert call_kwargs.kwargs["range"] == "Sheet1!A1:Z100"
