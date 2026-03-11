"""Google Sheets API client."""

import json
import logging
import os
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build, Resource
from googleapiclient.errors import HttpError
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception,
)

logger: logging.Logger = logging.getLogger(__name__)

_SCOPES: list[str] = ["https://www.googleapis.com/auth/spreadsheets"]


def _is_retryable_http_error(exc: BaseException) -> bool:
    """Return True for Google API 429 or 5xx errors."""
    if isinstance(exc, HttpError):
        return exc.status_code == 429 or exc.status_code >= 500
    return False


def _get_oauth_credentials(client_secrets_path: str, token_path: str) -> Credentials:
    """Load or refresh OAuth 2.0 user credentials, running the browser flow if needed.

    Args:
        client_secrets_path: Path to the OAuth 2.0 client secrets JSON file.
        token_path: Path where the access/refresh token is cached between runs.

    Returns:
        Valid OAuth 2.0 credentials.
    """
    creds: Credentials | None = None

    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, _SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            logger.info("Refreshing expired OAuth token")
            creds.refresh(Request())
        else:
            logger.info("Running OAuth 2.0 browser flow")
            flow: InstalledAppFlow = InstalledAppFlow.from_client_secrets_file(
                client_secrets_path, _SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open(token_path, "w") as token_file:
            token_file.write(creds.to_json())
        logger.info("OAuth token saved to %s", token_path)

    return creds


class SheetsClient:
    """Low-level client for the Google Sheets v4 API."""

    def __init__(
        self, credentials_path: str, sheet_id: str, token_path: str = "token.json"
    ) -> None:
        """Initialise with OAuth 2.0 credentials and a target sheet.

        Args:
            credentials_path: Path to the OAuth 2.0 client secrets JSON file.
            sheet_id: Google Sheets spreadsheet ID.
            token_path: Path to cache the access/refresh token between runs.
        """
        self._sheet_id: str = sheet_id
        creds: Credentials = _get_oauth_credentials(credentials_path, token_path)
        service: Resource = build("sheets", "v4", credentials=creds)
        self._sheets: Any = service.spreadsheets()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception(_is_retryable_http_error),
        reraise=True,
    )
    def write_rows(
        self, range_name: str, values: list[list[Any]]
    ) -> dict[str, Any]:
        """Write rows to the spreadsheet.

        Args:
            range_name: A1 notation range, e.g. ``Sheet1!A1``.
            values: 2-D list of cell values.

        Returns:
            Raw API response dict.

        Raises:
            HttpError: On non-retryable errors or after retries exhausted.
        """
        body: dict[str, Any] = {"values": values}
        logger.info(
            "Sheets write: %s (%d rows)", range_name, len(values)
        )
        result: dict[str, Any] = (
            self._sheets.values()
            .update(
                spreadsheetId=self._sheet_id,
                range=range_name,
                valueInputOption="RAW",
                body=body,
            )
            .execute()
        )
        logger.info("Sheets write complete: %s", result.get("updatedCells"))
        return result

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception(_is_retryable_http_error),
        reraise=True,
    )
    def clear_range(self, range_name: str) -> dict[str, Any]:
        """Clear a range in the spreadsheet.

        Args:
            range_name: A1 notation range to clear.

        Returns:
            Raw API response dict.

        Raises:
            HttpError: On non-retryable errors or after retries exhausted.
        """
        logger.info("Sheets clear: %s", range_name)
        result: dict[str, Any] = (
            self._sheets.values()
            .clear(
                spreadsheetId=self._sheet_id,
                range=range_name,
                body={},
            )
            .execute()
        )
        logger.info("Sheets clear complete")
        return result
