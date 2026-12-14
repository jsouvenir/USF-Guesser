# Getting Started

How to get USF Guessr running on your machine and how we work together. For the full plan (features, data model, API), see [DESIGN.md](DESIGN.md).

## What's running

`docker compose up` starts three containers on a private network:

| Service | What it is | Reachable at |
|---|---|---|
| `api` | FastAPI backend, built from `backend/Dockerfile` | `localhost:8000` |
| `db` | Postgres 18 + PostGIS | `localhost:5432` (containers use `db:5432`) |
| `redis` | Job queue (not used until Phase 3) | Containers only |

Database data lives in a Docker volume (`pgdata`), so it survives restarts.

## Prerequisites

- **Git**, plus the **GitHub CLI** (`gh`) for issues and pull requests
- **Docker Desktop**
- **uv** (`brew install uv`) for running backend tests and checks locally
- **Node.js 26** (`brew install node`) for the frontend

## First-time setup

**1. Clone the repo**
```
git clone git@github.com:jsouvenir/USF-Guesser.git
cd USF-Guesser
```

**2. Create your `.env`**
```
cp .env.example .env
```
Open `.env` and choose your own values for `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB`. They only exist on your machine.
- Stick to letters, numbers, and hyphens in the password. Characters like `@`, `:`, `/`, and `#` break the database URL.
- **Never commit `.env`.** It's already in `.gitignore`. Check `git status` before every commit.

**3. Start everything**
```
docker compose up --build
```
The first run downloads the Postgres and Redis images, which takes a few minutes. Look for `database system is ready to accept connections` and `Uvicorn running on http://0.0.0.0:8000`.

**4. Check it works.** In a second terminal:
```
curl localhost:8000/api/health
```
You should get `{"status":"ok"}`, which means the API reached the database. Interactive API docs are at `localhost:8000/docs`.

**5. Create the tables and seed the campus.** With the containers running, from `backend/`:
```
set -a; source ../.env; set +a
export DATABASE_URL="postgresql+psycopg://$POSTGRES_USER:$POSTGRES_PASSWORD@localhost:5432/$POSTGRES_DB"
uv run alembic upgrade head
uv run python -m app.seed
```
The first line loads your `.env` into this terminal. The second points at `localhost`, because you're running from your Mac, not inside a container. The seed adds the USF Tampa campus and is safe to run again; rerun it after changing `app/seed/usf_tampa.geojson`.

## Everyday commands

From the repo root:

| Command | What it does |
|---|---|
| `docker compose up --build` | Start everything, rebuilding the API if code changed |
| `docker compose up -d` | Start in the background (or press `d` while running) |
| `docker compose logs -f` | Follow logs from background containers |
| `docker compose down` | Stop and remove the containers. Data is kept. |
| `docker compose down -v` | Also **delete the database**, for a clean reset |
| `docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'` | Open a SQL shell. The container already has your `.env` values. |

### Database shell shortcut

Add this alias to `~/.zshrc` (your home folder, not the repo), then run `source ~/.zshrc`:
```
alias dbsh='docker compose exec db sh -c '\''psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'\'''
```
Now `dbsh` from the repo root opens psql. Useful commands inside it:

| Command | What it does |
|---|---|
| `\dt public.*` | List our tables (plain `\dt` also shows PostGIS's `tiger` and `topology` tables) |
| `\d photos` | Show a table's columns, indexes, and constraints |
| `\x` | Toggle vertical output for wide rows |
| `SELECT ST_AsText(boundary) FROM campuses;` | Show a geometry as readable text (WKT) |
| `\q` | Quit (or Ctrl+D) |

For a GUI, DBeaver (free) connects with host `localhost`, port `5432`, and your `.env` values, and can draw PostGIS geometries on a map.

## Backend checks (before every push)

From `backend/`:
```
uv sync
uv run ruff check --fix .
uv run ruff format .
uv run mypy app tests
uv run pytest
```
CI runs the same checks (without auto-fixing) on every pull request, and merging is blocked until they pass.

### Two kinds of tests

- **Unit tests** don't need Docker. `tests/conftest.py` sets a placeholder `DATABASE_URL`, and tests swap the database for fakes using FastAPI's dependency overrides.
- **Database tests** (like `tests/test_geo.py`) run real PostGIS queries. They use the `db_session` fixture, which **skips the test unless `TEST_DATABASE_URL` is set**. If `pytest` reports skipped tests, that's why; `uv run pytest -rs` prints the reason.

To run the database tests, start the db container, then from `backend/`:
```
set -a; source ../.env; set +a
export TEST_DATABASE_URL="postgresql+psycopg://$POSTGRES_USER:$POSTGRES_PASSWORD@localhost:5432/$POSTGRES_DB"
uv run pytest -v
```

In CI, a PostGIS service container runs alongside the job, `alembic upgrade head` applies every migration to it, and then all tests run with nothing skipped.

## Frontend

**First time:** the map needs a CARTO basemaps key. Request a free one at [carto.com/basemaps/apikey](https://carto.com/basemaps/apikey/), restricted to `localhost` (CARTO requires localhost on its own key, separate from production). Then:
```
cp .env.example .env.local    # paste your key into VITE_CARTO_KEY
```
`.env.local` is ignored by git. Vite reads it only at startup, so restart `npm run dev` after editing it.

From `frontend/`:
```
npm install
npm run dev        # http://localhost:5173
npm run format     # Prettier rewrites files to match the style
npm run lint && npm run build
```
CI runs `npm run format:check`, lint, and build on every pull request. Turning on format-on-save with the Prettier extension keeps you from forgetting.

## How we work

1. **Pick an issue** on GitHub and assign yourself.
2. **Branch from an up-to-date main:**
   ```
   git switch main
   git pull
   git switch -c feature/short-name
   ```
3. **Commit small and often,** using [Conventional Commits](https://www.conventionalcommits.org): `feat:`, `fix:`, `chore:`, `docs:`, `test:`, `ci:`, `refactor:`.
4. **Push and open a pull request** with `Closes #<issue>` in the description:
   ```
   git push -u origin feature/short-name
   gh pr create --title "feat: ..." --body "Closes #<issue>"
   ```
5. **Merge** once CI is green and it's reviewed.

Direct pushes to `main` are blocked. If you use an AI assistant, give it [DESIGN.md](DESIGN.md) first. Section 14 explains how it should help.

## Troubleshooting

- **`port is already allocated` on 5432:** a local Postgres is running on your machine. Stop it, or change the db mapping to `"5433:5432"`.
- **`no matching manifest for linux/arm64`:** the PostGIS image is amd64-only. The compose file already sets `platform: linux/amd64`; make sure you pulled the latest main.
- **`database_url Field required`:** `DATABASE_URL` isn't set. In Docker it comes from `.env` through Compose. To run uvicorn outside Docker, set it yourself with `localhost` as the host instead of `db`.
- **Imports suddenly missing after switching branches:** run `npm install` (or `uv sync` for the backend). `node_modules` and `.venv` aren't tracked by git, so they keep the previous branch's packages.
- **Changed your `.env` password but can't connect:** Postgres only reads those values the first time the volume is created. Run `docker compose down -v` to reset (this deletes local data).
