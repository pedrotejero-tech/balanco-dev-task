# CLAUDE.md — balanco-dev-task

## Project Overview

Pipeline that fetches the Top 10 movies in Sweden from the TMDB API and writes the results to a Google Sheet via the Google Sheets API.

## Tech Stack

- **Python** managed via **pyenv** + **poetry**
- **Pydantic** for data models
- **TMDB API** as data source
- **Google Sheets API** as output
- **pytest** for unit tests

## Project Structure

```
balanco-dev-task/
├─ src/
│  ├─ clients/
│  │  ├─ tmdb_client.py       # Raw HTTP calls to TMDB API
│  │  └─ sheets_client.py     # Raw calls to Google Sheets API
│  │
│  ├─ services/
│  │  └─ movie_service.py     # Business logic + data transformation
│  │
│  ├─ models/
│  │  └─ movie.py             # Pydantic data model for Movie
│  │
│  ├─ config.py               # Env vars + search filter constants
│  └─ main.py                 # Entry point, orchestrates the pipeline
│
├─ tests/                     # Unit tests (mirrors src/ structure)
├─ requirements.txt           # Kept in sync with pyproject.toml
├─ .env.example               # Template for required env vars
├─ .env                       # Actual secrets — NEVER commit
├─ .gitignore
├─ pyproject.toml             # Poetry config
└─ README.md
```

## Architecture

```
External APIs
      ↓
API Clients          (src/clients/)     — only raw HTTP, no logic
      ↓
Business Logic       (src/services/)    — orchestration + transformation
      ↓
Data Model           (src/models/)      — Pydantic validation
      ↓
Output               (Google Sheets)
```

**Key separation rule:** clients never transform data — they only fetch/push raw payloads. All cleaning and transformation lives in `movie_service.py`.

### Pipeline flow

```
main.py → movie_service.py → tmdb_client.py → TMDB API
                           → sheets_client.py → Google Sheets API
```

## Coding Standards

- **Type hints** on every function signature and class attribute
- **Docstrings** on every public function and class (Google style)
- **Clean, atomic functions** — one responsibility per function
- **Pydantic models** for all external data (no raw dicts passed around)
- **Logging** via the stdlib `logging` module — no `print()` statements
- **Error handling** with explicit exceptions; API calls must implement a **retry strategy** (e.g. tenacity or manual exponential backoff)
- **No secrets in code** — all credentials via `.env` / `config.py`

## Environment Variables

Defined in `.env` (see `.env.example`). Loaded and validated in `src/config.py`.

Required variables:
- `TMDB_API_KEY` — TMDB API v3 read token
- `TMDB_REGION` — e.g. `SE` for Sweden
- `GOOGLE_SHEETS_CREDENTIALS_PATH` — path to the service account JSON
- `GOOGLE_SHEET_ID` — target spreadsheet ID

## Testing

- Tests live in `tests/`, mirroring `src/` structure
- Use **pytest**
- Mock all external API calls (no real HTTP in unit tests)
- Run with: `poetry run pytest`

## Git Rules

- Never commit `.env` or any credentials file
- Never commit `*.json` service account files
- Commit messages: short imperative, e.g. `add tmdb client with retry logic`

## What NOT to do

- Do not put business logic inside clients
- Do not put HTTP calls inside services
- Do not use `print()` — use `logging`
- Do not pass raw API response dicts between layers — always convert to Pydantic models first
- Do not add speculative abstractions or features not in scope
