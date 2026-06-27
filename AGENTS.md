# Repository Guidelines

## Project Structure & Module Organization

This repository is a small full-stack quantitative trading system. Backend code lives in `backend/app`, with API routes in `backend/app/api`, configuration and database setup in `backend/app/core`, SQLAlchemy models and Pydantic schemas in `backend/app/models`, and quantitative services in `backend/app/services`. Runtime data and examples are under `backend/storage`, including uploaded datasets, local SQLite data, sample prices, and strategy scripts. Frontend code lives in `frontend/src`, with the Vue entrypoint in `frontend/src/main.js`, the main application in `frontend/src/App.vue`, and shared styles in `frontend/src/style.css`.

## Build, Test, and Development Commands

- `cd backend && python app/main.py`: starts the FastAPI backend on `127.0.0.1:8000`.
- `cd backend && uvicorn app.main:app --reload`: starts the backend with reload for development.
- `cd backend && python3 -m compileall app`: performs a quick Python syntax/import compile check.
- `cd frontend && npm install`: installs Vue/Vite dependencies.
- `cd frontend && npm run dev`: starts the frontend development server.
- `cd frontend && npm run build`: builds the frontend for production.

## Coding Style & Naming Conventions

Use 4-space indentation for Python and 2-space indentation for Vue/JavaScript/CSS. Keep backend modules focused by domain: route handlers belong in `api`, data/business logic in `services`, and persistence models in `models`. Use `snake_case` for Python functions, variables, and file names; use `camelCase` for JavaScript variables and functions. Prefer explicit names such as `run_vector_backtest`, `clean_market_data`, or `drawBacktestChart` over abbreviations.

## Feature Scope Notes

The system currently includes user/role management, large-model registry, prompt management, data source registration, dataset import/cleaning/feature engineering, dataset charting, strategy upload/management, and historical backtesting. Management pages support pagination, configurable page size, keyword search, fuzzy/exact matching, CRUD actions, and detail views where applicable. Historical backtests support naming, description, editing, deletion, rerun, metric detail, and charting of equity, daily return, and position signal. Dataset charting supports selecting an index column for the x-axis and selecting one or more numeric columns for line charts, with clickable legends to show/hide individual series.

## Frontend Experience Notes

- Light/dark theme toggle is driven by a `data-theme` attribute on the root element and CSS custom properties in `frontend/src/style.css`; the choice persists in `localStorage`.
- The sidebar uses a flex layout with `overflow-y: auto` so all menu items remain reachable on short viewports.
- All data lists track per-list loading state (`listLoading`), error state (`listError`), and request sequence (`listRequestSeq`) to render skeleton rows, empty-state rows, and a retry button on failure.
- List fetching flows through `loadPaged(k, path, target)`; race conditions are guarded by comparing the sequence id before applying results.
- User feedback uses a toast system (`pushToast`/`dismissToast`) instead of a single status line; destructive actions go through a confirmation dialog (`confirmAction`/`runConfirm`).
- Tables support sticky headers (`thead th { position: sticky }`) and a generic CSV exporter (`exportCsv(filename, rows, columns)`) wired into the user, LLM task, company profile, dataset, and backtest toolbars.
- The LLM task and backtest lists support `date_from`/`date_to` range filters backed by the `apply_date_range` helper in `backend/app/api/deps.py`.

## Database and Schema Changes

The backend uses SQLAlchemy `create_all` for initial table creation and lightweight startup checks for selected SQLite schema additions. When adding fields to existing models, update all of the following together: SQLAlchemy entity in `backend/app/models/entities.py`, Pydantic schema in `backend/app/models/schemas.py`, affected API handlers, and startup schema compatibility logic when old local SQLite databases may already exist.

## Testing Guidelines

There is no formal test suite yet. For backend changes, run `python3 -m compileall app` from `backend` at minimum. When adding tests, place them under `backend/tests` and name files `test_<feature>.py`. Frontend changes should be checked with `npm run build` once dependencies are installed. Add focused tests for shared logic such as backtest metrics, data cleaning, strategy signal validation, and API pagination/search behavior.

## Commit & Pull Request Guidelines

This directory currently has no Git history, so use concise imperative commit messages, for example `Add strategy upload validation` or `Document backtest metrics`. Pull requests should include a short summary, affected backend/frontend areas, validation commands run, and screenshots for UI changes. Link related issues when available.

## Security & Configuration Tips

Do not commit real API keys, database credentials, uploaded datasets, or generated local databases. Use `backend/.env` for settings such as `QTS_TDENGINE_DSN` and `QTS_OPENAI_API_KEY`. Large-model keys entered in the frontend should use password inputs and should not be rendered in tables. Uploaded Python strategy scripts are executable code; keep validation strict and avoid adding features that allow strategies to access secrets, spawn processes, or perform network calls.
