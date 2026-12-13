# USF Guessr

A GeoGuessr-style game for the USF Tampa campus. You see a photo taken somewhere on campus, drop a pin where you think it was taken, and score points based on how close you were.

**Status:** in early development. Launching at [usfguessr.com](https://usfguessr.com) in spring 2027.

## Planned features

- **Daily challenge:** the same 3 photos for everyone each day, from easy to hard, with a shareable score
- **Unlimited mode:** endless random rounds
- **Play instantly:** no sign-up needed. Sign in with Google to join the leaderboard and keep streaks across devices.
- **Photo submissions:** players add their own campus spots, checked automatically and reviewed before going live

## Tech stack

- **Backend:** Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL + PostGIS (GeoAlchemy2, Shapely)
- **Frontend:** React, TypeScript, Vite, React Router, Tailwind CSS, Leaflet
- **Infrastructure:** Docker, GitHub Actions, AWS (EC2, S3, CloudFront), Terraform

## Progress

- [x] FastAPI backend with a database-backed health check
- [x] Docker Compose stack: API, Postgres with PostGIS, Redis
- [x] CI on every pull request: backend linting, formatting, strict type checking, and tests; frontend formatting, linting, and build
- [x] Database schema and migrations (7 tables, PostGIS, Alembic)
- [x] Seed script for the USF Tampa campus boundary (safe to rerun)
- [x] Frontend scaffold: routing with placeholder pages, Tailwind, Prettier
- [x] Terraform and a GitHub Actions deploy workflow, built for a course assignment on AWS Learner Lab ([infra/README.md](infra/README.md))
- [ ] Core game: photos, guessing, scoring
- [ ] Accounts and leaderboard
- [ ] Photo submissions
- [ ] Production deploy to AWS

## Running it locally

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup. The short version:

```bash
cp .env.example .env    # fill in your own values
docker compose up --build
curl localhost:8000/api/health
```

Then create the tables and seed the campus from `backend/` (see step 5 in [CONTRIBUTING.md](CONTRIBUTING.md#first-time-setup) for loading `.env` first):

```bash
uv run alembic upgrade head
uv run python -m app.seed
```

## Docs

- [DESIGN.md](DESIGN.md): the full design, data model, API, and roadmap
- [CONTRIBUTING.md](CONTRIBUTING.md): setup and workflow

---

Not affiliated with the University of South Florida.