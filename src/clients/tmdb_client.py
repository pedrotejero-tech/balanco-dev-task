"""TMDB API client."""

import logging
from typing import Any

import requests
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception,
)

logger: logging.Logger = logging.getLogger(__name__)

_TMDB_BASE_URL: str = "https://api.themoviedb.org"


def _is_retryable(exc: BaseException) -> bool:
    """Return True for HTTP 429 or 5xx responses."""
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        return exc.response.status_code == 429 or exc.response.status_code >= 500
    return False


class TMDBClient:
    """Low-level HTTP client for the TMDB API v3."""

    def __init__(self, api_key: str) -> None:
        """Initialise with a TMDB API read-access token.

        Args:
            api_key: TMDB API v3 bearer token.
        """
        self._session: requests.Session = requests.Session()
        self._session.headers.update(
            {
                "Authorization": f"Bearer {api_key}",
                "Accept": "application/json",
            }
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception(_is_retryable),
        reraise=True,
    )
    def discover_movies(self, params: dict[str, Any]) -> dict[str, Any]:
        """Fetch movies from the TMDB discover endpoint.

        Args:
            params: Query-string parameters forwarded to /3/discover/movie.

        Returns:
            Raw JSON response as a dict.

        Raises:
            requests.HTTPError: On non-retryable HTTP errors or after retries exhausted.
        """
        url: str = f"{_TMDB_BASE_URL}/3/discover/movie"
        logger.info("TMDB request: GET %s params=%s", url, params)
        response: requests.Response = self._session.get(url, params=params)
        response.raise_for_status()
        logger.info("TMDB response: %s", response.status_code)
        result: dict[str, Any] = response.json()
        return result
