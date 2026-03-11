# TMDB Top Movies Pipeline

A Python pipeline that fetches the top-rated movies currently playing in a given region from the [TMDB API](https://developer.themoviedb.org/docs) and exports the results to a Google Sheet via the [Google Sheets API](https://developers.google.com/sheets/api).

Built as a technical assessment for Balanco.

## Table of Contents

- [Features](#features)
- [Project Structure](#project-structure)
- [Architecture and Design](#architecture-and-design)
- [Core Components](#core-components)
- [Setup](#setup)
- [Configuration](#configuration)
- [Usage](#usage)
- [Testing](#testing)
- [Possible Improvements](#possible-improvements)

## Features

- Discover movies by region, date range, vote count, and sort criteria via TMDB's `/discover/movie` endpoint
- Configurable number of results (default: top 10)
- Automatic retry with exponential backoff on transient API errors (429, 5xx)
- Strict data validation through Pydantic models — no raw dicts cross layer boundaries
- CLI interface with full parameter control
- Outputs a ranked table with title, release date, popularity, rating, overview, and direct TMDB links

## Project Structure

```
balanco-dev-task/
├── src/
│   ├── clients/
│   │   ├── tmdb_client.py          # HTTP client for TMDB API
│   │   └── sheets_client.py        # HTTP client for Google Sheets API
│   ├── services/
│   │   └── movie_service.py        # Business logic and data transformation
│   ├── models/
│   │   └── movie.py                # Pydantic data models
│   ├── config.py                   # Environment settings and search parameters
│   └── main.py                     # CLI entry point
├── tests/                          # Unit tests (mirrors src/ structure)
├── pyproject.toml                  # Poetry configuration
├── requirements.txt                # Pinned dependencies
├── .env.example                    # Template for required environment variables
└── CLAUDE.md                       # AI assistant instructions
```

## Architecture and Design

The project follows a **layered architecture** with strict separation of concerns:

```
CLI (main.py)
  │
  ▼
Service Layer (movie_service.py)     ← orchestration + data transformation
  │                │
  ▼                ▼
TMDB Client    Sheets Client         ← raw HTTP only, no business logic
  │                │
  ▼                ▼
TMDB API       Google Sheets API
```

**Design principles:**

- **Clients are thin wrappers** — they perform raw HTTP calls and return unprocessed responses. No data transformation or business logic lives in the client layer.
- **Services own the logic** — `MovieService` orchestrates the full pipeline: fetch raw data, validate it through Pydantic models, transform it into sheet-ready rows, and push to Google Sheets.
- **Pydantic enforces contracts** — every piece of external data is validated through a model before crossing a boundary. The `Movie` model handles edge cases like empty release dates from TMDB, and `SearchParams` validates sort values and date ranges at construction time.
- **Dependency injection** — `MovieService` receives its clients as constructor arguments, making it straightforward to test with mocks and to swap implementations.
- **Retry resilience** — both API clients use [tenacity](https://tenacity.readthedocs.io/) for automatic retries with exponential backoff on transient errors (HTTP 429 rate limits and 5xx server errors), with a maximum of 3 attempts.

## Core Components

### `src/config.py` — Configuration

- **`Settings`**: loads secrets (`TMDB_API_KEY`, `GOOGLE_SHEET_ID`, etc.) from `.env` using `pydantic-settings`. Cached via `@lru_cache` so it is only read once.
- **`SearchParams`**: runtime parameters for the TMDB query (region, sort order, date range, vote count threshold, number of results). Validated at construction with custom Pydantic validators.

### `src/models/movie.py` — Data Models

- **`Movie`**: Pydantic model representing a single movie. Includes a computed `tmdb_url` field and handles TMDB's empty-string release dates gracefully.
- **`TMDBDiscoverResponse`**: wraps the paginated response from TMDB's discover endpoint.

### `src/clients/tmdb_client.py` — TMDB Client

Manages a persistent `requests.Session` with bearer-token authentication. Exposes a single `discover_movies()` method that forwards query parameters to `/3/discover/movie` and returns the raw JSON response. Retries automatically on rate limits and server errors.

### `src/clients/sheets_client.py` — Google Sheets Client

Authenticates via OAuth 2.0 user credentials. On first run a browser window opens for Google login; the resulting token is cached in `token.json` and refreshed automatically on subsequent runs. Exposes two methods:
- `clear_range()` — clears existing data before writing
- `write_rows()` — writes a 2D list of values to a specified range

Both methods retry on transient Google API errors.

### `src/services/movie_service.py` — Movie Service

Orchestrates the pipeline in three steps:
1. **Fetch** — queries TMDB via the client, validates the response into `Movie` models, and slices to the requested `top_n`.
2. **Prepare** — transforms the list of movies into a 2D array with a header row, ready for Sheets.
3. **Write** — clears the target range and writes the prepared data.

### `src/main.py` — Entry Point

Parses CLI arguments, builds `SearchParams`, wires up clients and service, and runs the pipeline. Handles `KeyboardInterrupt` and top-level exceptions with proper exit codes and logging.

## Setup

### Prerequisites

- Python 3.11+
- [Poetry](https://python-poetry.org/docs/#installation)
- A [TMDB account](https://www.themoviedb.org/signup) with an API read access token
- A Google Cloud project with the Sheets API enabled and an OAuth 2.0 client credentials JSON file

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd balanco-dev-task

# Install dependencies
poetry install
```

## Configuration

Copy the example environment file and fill in your credentials:

```bash
cp .env.example .env
```

| Variable | Description | Example |
|---|---|---|
| `TMDB_API_KEY` | TMDB API v3 read access token | `eyJhbGciOi...` |
| `TMDB_REGION` | Default ISO 3166-1 region code | `SE` |
| `GOOGLE_SHEETS_CREDENTIALS_PATH` | Path to the OAuth 2.0 client secrets JSON file | `./client_secret.json` |
| `GOOGLE_SHEET_ID` | Target Google Sheets spreadsheet ID | `1BxiMVs0XRA...` |
| `GOOGLE_OAUTH_TOKEN_PATH` | Where to cache the OAuth token between runs (auto-created) | `token.json` |

> **Note:** The `.env` file and any `*.json` credential files are git-ignored and must never be committed.

### Google Sheets setup

1. Create a Google Cloud project and enable the **Google Sheets API**.
2. Go to **APIs & Services → Credentials** and create an **OAuth 2.0 Client ID** (Desktop app type).
3. Download the client secrets JSON and set `GOOGLE_SHEETS_CREDENTIALS_PATH` to its path.
4. On the first run a browser window will open — log in with the Google account that owns the spreadsheet and grant access.
5. The resulting token is saved to `token.json` (or the path in `GOOGLE_OAUTH_TOKEN_PATH`) and reused on all subsequent runs.

## Usage

Run with default settings (top 10 movies in Sweden, sorted by popularity):

```bash
poetry run python -m src.main
```

### CLI Options

| Flag | Description | Default |
|---|---|---|
| `--region` | ISO 3166-1 country code | `TMDB_REGION` env var (`SE`) |
| `--sort-by` | TMDB sort field | `popularity.desc` |
| `--date-from` | Earliest release date (ISO format) | None |
| `--date-to` | Latest release date (ISO format) | None |
| `--vote-count-min` | Minimum vote count filter | None |
| `--top-n` | Number of movies to return | `10` |
| `--sheet-range` | Target range in A1 notation | `Sheet1!A1` |

### Examples

```bash
# Top 5 highest-rated movies in the US with at least 100 votes
poetry run python -m src.main --region US --sort-by vote_average.desc --vote-count-min 100 --top-n 5

# Movies released in 2024, sorted by revenue
poetry run python -m src.main --date-from 2024-01-01 --date-to 2024-12-31 --sort-by revenue.desc

# Write results to a specific sheet tab
poetry run python -m src.main --sheet-range "Q1 2024!A1"
```

### Available sort values

`popularity.asc`, `popularity.desc`, `revenue.asc`, `revenue.desc`, `primary_release_date.asc`, `primary_release_date.desc`, `vote_average.asc`, `vote_average.desc`, `vote_count.asc`, `vote_count.desc`

## Testing

All external API calls are mocked — no real HTTP requests are made during tests.

```bash
# Run all tests
poetry run pytest

# Run with verbose output
poetry run pytest -v
```

## Possible Improvements

- **Pagination support** — currently only the first page of TMDB results is fetched; for large queries this limits the candidate pool before ranking.
- **Genre resolution** — the TMDB discover endpoint returns genre IDs; a follow-up call to `/genre/movie/list` could map them to human-readable names and include them in the sheet output.
- **Scheduling** — wrap the pipeline in a cron job or a lightweight scheduler (e.g. APScheduler, Cloud Scheduler) for periodic automatic updates.
- **Multiple output targets** — abstract the output layer behind an interface so results can be written to CSV, a database, or other destinations without modifying the service.
- **Async HTTP** — replace `requests` with `httpx` or `aiohttp` for concurrent API calls, which would matter if pagination or multiple endpoints are introduced.
- **Integration tests** — add a separate test suite that runs against the real APIs in a staging environment, gated behind an environment flag.
- **CI/CD pipeline** — add GitHub Actions (or equivalent) for automated linting, type checking (`mypy`), and test execution on every push.
- **Docker support** — containerize the application for reproducible deployments and easier credential management via environment variables or secrets managers.
