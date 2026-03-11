"""Tests for src.clients.tmdb_client — TMDBClient."""

import responses
import pytest

from src.clients.tmdb_client import TMDBClient

_DISCOVER_URL = "https://api.themoviedb.org/3/discover/movie"

_SAMPLE_RESPONSE = {
    "page": 1,
    "results": [],
    "total_pages": 0,
    "total_results": 0,
}


class TestTMDBClient:
    """Tests for the TMDBClient."""

    @responses.activate
    def test_discover_movies_success(self) -> None:
        """Successful request returns parsed JSON."""
        responses.add(responses.GET, _DISCOVER_URL, json=_SAMPLE_RESPONSE, status=200)

        client = TMDBClient(api_key="test-token")
        result = client.discover_movies({"region": "SE"})

        assert result == _SAMPLE_RESPONSE
        assert "Bearer test-token" in responses.calls[0].request.headers["Authorization"]

    @responses.activate
    def test_discover_movies_retries_on_429(self) -> None:
        """Client retries on 429 and succeeds on subsequent attempt."""
        responses.add(responses.GET, _DISCOVER_URL, status=429)
        responses.add(responses.GET, _DISCOVER_URL, json=_SAMPLE_RESPONSE, status=200)

        client = TMDBClient(api_key="test-token")
        result = client.discover_movies({"region": "SE"})

        assert result == _SAMPLE_RESPONSE
        assert len(responses.calls) == 2

    @responses.activate
    def test_discover_movies_retries_on_500(self) -> None:
        """Client retries on 500 and succeeds on subsequent attempt."""
        responses.add(responses.GET, _DISCOVER_URL, status=500)
        responses.add(responses.GET, _DISCOVER_URL, json=_SAMPLE_RESPONSE, status=200)

        client = TMDBClient(api_key="test-token")
        result = client.discover_movies({"region": "SE"})

        assert result == _SAMPLE_RESPONSE
        assert len(responses.calls) == 2

    @responses.activate
    def test_discover_movies_raises_on_persistent_5xx(self) -> None:
        """Client raises after exhausting retries on 5xx."""
        responses.add(responses.GET, _DISCOVER_URL, status=503)
        responses.add(responses.GET, _DISCOVER_URL, status=503)
        responses.add(responses.GET, _DISCOVER_URL, status=503)

        client = TMDBClient(api_key="test-token")
        with pytest.raises(Exception):
            client.discover_movies({"region": "SE"})

        assert len(responses.calls) == 3

    @responses.activate
    def test_discover_movies_raises_on_4xx(self) -> None:
        """Client does NOT retry on non-retryable 4xx errors."""
        responses.add(responses.GET, _DISCOVER_URL, status=401)

        client = TMDBClient(api_key="bad-token")
        with pytest.raises(Exception):
            client.discover_movies({"region": "SE"})

        assert len(responses.calls) == 1
