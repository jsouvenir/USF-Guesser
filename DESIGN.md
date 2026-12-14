# USF Guessr: Design Doc

> **usfguessr.com** (usfguesser.com redirects to it). A GeoGuessr-style game for the USF Tampa campus: you see a photo taken somewhere on campus, drop a pin where you think it was taken, and score points based on how close you were.

This doc is the shared source of truth for the project. If you use an AI assistant, give it this whole file first (see [Working with AI assistants](#14-working-with-ai-assistants)).

---

## 1. Goals

- **Real users:** launch to USF students in the first week of the Spring 2027 semester.
- **Portfolio quality:** a production-grade Python backend, SQL with PostGIS, Docker, AWS, Terraform, and CI/CD.
- **Learning:** every contributor understands the code they ship.

**Not in v1:** native mobile apps, multiple campuses, payments, real-time multiplayer.

---

## 2. Product

### Game modes
- **Daily challenge:** the same 3 photos for everyone each day. Round 1 is easy, round 2 medium, round 3 hard. One attempt per player per day, with a shareable result (Wordle-style).
- **Unlimited:** endless random rounds. Doesn't count toward the leaderboard.

### Photo pools: daily first, then unlimited
Daily photos must be unseen, or players could learn the answer in unlimited mode first.
- **Daily pool:** approved photos with `unlimited_eligible = false` that have never been in a daily. New photos, including approved submissions, start here.
- **Unlimited pool:** approved photos with `unlimited_eligible = true`. A photo joins after its daily date has passed (the nightly job sets the flag).
- **At launch:** the import script puts about half of the starter photos straight into the unlimited pool, so unlimited isn't empty on day one.
- **Never in unlimited:** today's daily photos, or any photo already scheduled for an upcoming daily.
- **Supply:** dailies use 3 fresh photos a day, about 90 a month. If fresh photos for any difficulty run low, the daily falls back to the least recently used daily photo older than 60 days, and the admin page warns when fewer than 14 days of fresh photos remain.

### Core loop
1. A photo is shown, with a campus map below it.
2. The player drops a pin and submits.
3. The server scores the guess, then reveals the true location, the distance, the score, and a line between the two pins.
4. After round 3: total score, rank, and a share button.

### Scoring
- 5,000 points max per round, 15,000 per daily challenge.
- Distance of 10 m or less: 5,000 points. 1,500 m or more: 0 points.
- In between: exponential decay. Starting formula: `round(5000 * exp(-(d - 10) / 300))`, where `d` is in meters. Tune after playtesting.
- Scoring lives in one function in `backend/app/services/scoring.py`, with unit tests.

### Accounts: guest-first
- **No sign-in popup, ever.** Opening the site drops you straight into round 1 of today's challenge.
- On the first visit, the server issues an anonymous `guest_id` in an httpOnly cookie, and all of that player's games are saved under it.
- **Google sign-in is optional** and unlocks a name on the leaderboard, streaks that sync across devices, and photo submissions.
- On sign-in, the player's existing guest games are claimed by their account, so no progress is lost.
- Sign-in is encouraged with **inline banners at good moments**, never blocking modals:
  - Final results: "You scored 12,400, which would be #37 today. Sign in to put your name on the leaderboard."
  - Leaderboard: a placeholder row for them, "You (guest): would be #37."
  - Streaks: "3-day streak! Sign in so you don't lose it if you switch devices."
- The leaderboard only shows signed-in players.

### Photo submissions (launch feature)
- Signed-in users only, which cuts down on spam.
- Flow: upload a photo, drop a pin at the true location, add an optional note.
- The server runs automatic checks, then an admin approves or rejects it and sets its difficulty.
- **Submission rules:** on the Tampa campus; outdoors or public indoor spaces only; no identifiable people as the subject; no restricted areas.

### Admin
- **Review queue:** shows the photo, the submitter's pin, the location from the photo's GPS metadata if present, and automatic flags (duplicate, blurry, GPS mismatch, missing GPS, outside campus). Actions: approve with a difficulty (easy, medium, or hard), or reject with a reason.
- Nice to have: manually choose a day's daily challenge photos.

---

## 3. Architecture

```
Player's browser
      │
  CloudFront (CDN + HTTPS, one domain)
   ├── S3: frontend build + processed photos
   └── /api/* → EC2 instance (Docker Compose)
                 ├── api      (FastAPI + uvicorn)
                 ├── worker   (RQ: photo processing, nightly jobs)
                 ├── redis    (job queue)
                 └── db       (Postgres + PostGIS)

GitHub Actions: lint, type-check, test, build, deploy
Terraform:      creates and manages all AWS resources
```

The same containers run locally (Docker Compose), in CI, and in production.

---

## 4. Tech stack

| Area | Choice |
|---|---|
| Frontend | React + TypeScript (Vite `react-ts` template), Tailwind CSS, React Router, react-leaflet |
| Map tiles | Hosted provider with a free tier (MapTiler, Stadia Maps, or Carto). Attribution required. Don't use OpenStreetMap's public tile servers. |
| Backend | Python 3.11, FastAPI, Pydantic, SQLAlchemy 2, Alembic, GeoAlchemy2, psycopg, pydantic-settings |
| Database | PostgreSQL + PostGIS |
| Jobs | Redis + RQ |
| Images | Pillow + pillow-heif (iPhone HEIC support) |
| Auth | Google sign-in via Authlib; session in an httpOnly cookie |
| Storage | S3 (presigned uploads), CloudFront |
| Domains and DNS | Cloudflare Registrar and DNS: usfguessr.com (main), usfguesser.com (301 redirect) |
| Hosting | EC2 running Docker Compose (v1) |
| Infra as code | Terraform (state in S3 with native locking) |
| CI/CD | GitHub Actions; AWS access through OIDC (no stored keys) |
| Monitoring | Sentry (errors), CloudWatch (logs) |
| Python tooling | uv (`uv sync --locked`), Ruff, mypy (strict, Pydantic plugin), pytest, httpx2 |
| JS tooling | npm, ESLint |

---

## 5. Data model

Built as SQLAlchemy models in `backend/app/models/` (one file per table) with Alembic migrations in `backend/alembic/versions/`. All locations are PostGIS `geography` in SRID 4326 (longitude/latitude) with GiST indexes; `ST_Distance` on geography returns meters. Enums are Postgres enum types.

| Table | One row is | Columns |
|---|---|---|
| `campuses` | A campus | `id`, `slug` (unique), `name` (unique), `boundary` (polygon), `created_at` |
| `users` | A signed-in player | `id`, `google_sub` (unique), `email` (unique), `display_name`, `is_admin` (default false), `created_at` |
| `photos` | A photo and its true location | `id`, `campus_id`, `s3_key`, `location` (point), `difficulty` (`easy` / `medium` / `hard`, null until approved), `status` (`pending` / `approved` / `rejected`, default pending), `source` (`admin` / `submission`), `unlimited_eligible` (default false), `submitted_by`, `exif_location` (point, nullable), `flags` (JSONB, default `{}`), `reject_reason`, `created_at`, `reviewed_at`, `reviewed_by` |
| `daily_challenges` | One day's challenge for a campus | `id`, `campus_id`, `date`, `created_at` |
| `daily_challenge_photos` | One round of a daily challenge | `daily_challenge_id`, `round_number`, `photo_id` (primary key: challenge + round) |
| `games` | One play-through | `id`, `campus_id`, `mode` (`daily` / `unlimited`), `daily_challenge_id` (nullable), `user_id` (nullable), `guest_id` (UUID, nullable), `total_score` (default 0), `started_at`, `completed_at` (null until finished) |
| `rounds` | One round of a game | `id`, `game_id`, `round_number`, `photo_id`, `started_at`, `guess_location` (point), `distance_m`, `score`, `guessed_at` (the last four are null until the guess) |

**Rules the database enforces**
- `photos`: an approved photo must have a difficulty.
- `daily_challenges`: one challenge per campus per date.
- `daily_challenge_photos`: round 1 to 3; a photo appears at most once per challenge.
- `games`: every game has a `user_id` or a `guest_id`; daily games have a challenge and unlimited games don't; one daily game per player per challenge (separately for users and guests).
- `rounds`: one row per round number per game; round numbers start at 1; score is 0 to 5,000; the guess fields are set together or not at all.

**Rounds are created when they start, not when guessed.** The server picks the round's photo (from the daily challenge, or at random from the unlimited pool) and saves it before sending the photo. The guess request then carries only a location, so a client can't choose which photo it answers. Every guess stays logged, which enables automatic difficulty calibration later.

**Indexes** beyond primary keys and unique constraints: `photos.campus_id`, `photos.status`, `photos.submitted_by`, `daily_challenge_photos.photo_id`, `games.campus_id`, `games.user_id`, `games.guest_id`, `rounds.photo_id`.

**Migration notes**
- `alembic/env.py` reads the URL from app settings, and its `include_object` skips tables with no model, so autogenerate ignores the PostGIS `tiger` and `topology` tables the image installs.
- Autogenerate creates enum types implicitly but doesn't drop them: add `sa.Enum(name=...).drop(op.get_bind(), checkfirst=True)` to `downgrade()` for each new enum.
- Read every generated migration, and test `upgrade head`, `downgrade -1`, `upgrade head` before committing.

---

## 6. API

All routes are under `/api`, return JSON, and use lowercase, plural, hyphenated paths.

**Core rule: never send a photo's true location to the client before that round's guess is submitted.**

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | API and database status |
| POST | `/api/games` | Start a game. Body: `{ "mode": "daily" \| "unlimited" }`. Returns the game ID and the first round's photo URL. Resumes today's daily if one already exists. |
| GET | `/api/games/{game_id}` | Current game state |
| POST | `/api/games/{game_id}/guesses` | Submit a guess for the current round: `{ "lat", "lng" }`. The server already knows the round's photo. Returns distance, score, true location, and the next photo. |
| GET | `/api/leaderboard/daily?date=` | Daily leaderboard (signed-in players only), plus the current player's would-be rank |
| GET | `/api/auth/google/login` | Start Google sign-in |
| GET | `/api/auth/google/callback` | Finish sign-in, create a session, claim guest games |
| POST | `/api/auth/logout` | End the session |
| GET | `/api/me` | Current player: signed-in user or guest, plus stats and streak |
| POST | `/api/submissions/upload-url` | Get a presigned S3 upload URL (signed-in users only) |
| POST | `/api/submissions` | Create a submission: `{ "s3_key", "lat", "lng", "note" }` |
| GET | `/api/submissions/mine` | The player's own submissions and their status |
| GET | `/api/admin/submissions?status=pending` | Review queue (admins only) |
| POST | `/api/admin/submissions/{id}/approve` | Approve: `{ "difficulty" }` |
| POST | `/api/admin/submissions/{id}/reject` | Reject: `{ "reason" }` |

The daily challenge resets at **midnight America/New_York**.

---

## 7. Background jobs (worker)

**process_submission** (queued when a submission is created)
1. Download the original from S3.
2. Decode it, including HEIC.
3. Read GPS metadata if present, then **strip all metadata**.
4. Resize (about 1600 px on the long edge) and make a thumbnail. Save the processed versions.
5. Compute a perceptual hash, and flag near-duplicates of existing photos.
6. Compute a blur score, and flag blurry photos.
7. Compare the GPS location to the submitter's pin. Flag a mismatch over about 75 m.
8. Check that the pin is inside the campus boundary.
9. Save the flags. **Missing GPS is a flag for manual review, not a rejection.**

**pick_daily_challenge** (nightly, before midnight ET)
- Pick tomorrow's challenge: one photo per difficulty from the daily pool. Fall back to the least recently used daily photo older than 60 days if a difficulty runs out.
- Set `unlimited_eligible = true` on yesterday's daily photos, moving them into the unlimited pool.

**backup_db** (nightly)
- `pg_dump` to S3.

---

## 8. Frontend

### Routes
- `/`: today's daily challenge, playable immediately
- `/unlimited`
- `/leaderboard`
- `/submit`: shows a sign-in prompt inline if signed out
- `/admin`: admins only
- How-to-play and other links live in a small menu

### Main components
`PhotoViewer`, `GuessMap` (react-leaflet), `RoundResult`, `FinalResult` (with share), `SignInBanner`, `Leaderboard`, `SubmitForm`, `AdminQueue`

### Layout and design
- **Footer on every page:** "Not affiliated with the University of South Florida." Never use USF logos or official marks.
- **Mobile-first:** photo on top, map below, with a toggle to expand the map. Most players will arrive from a link on their phone.
- First visit: a one-line hint above the map ("Tap where you think this photo was taken"), not a popup.
- **Design rules:**
  - USF green and gold (check the USF brand guide for exact colors), plus neutrals
  - One display font and one body font
  - Tailwind's spacing scale, used consistently
  - No purple gradients, glassy cards, or emoji headings
  - Copy with local personality
- All API calls go through one module, `src/api/`.

---

## 9. Security and privacy

- Strip all metadata from photos before serving them.
- All scoring happens on the server. Rate-limit guesses and uploads.
- Cookies are httpOnly, Secure, and SameSite.
- Presigned uploads have a size limit, allowed content types, and a short expiry.
- Secrets come from environment variables locally and from AWS in production. **Never commit `.env`.**
- Store only the minimum user data: Google ID, email, display name.

---

## 10. Infrastructure and deployment

**Local**
- `docker compose up` runs the API, worker, Postgres with PostGIS, and Redis.
- The `postgis/postgis` image is amd64-only, so Compose sets `platform: linux/amd64` (emulated on Apple Silicon). Postgres 18 images mount data at `/var/lib/postgresql`.
- The frontend runs with `npm run dev`, which proxies `/api` to the backend.
- Photo storage goes through an interface: local disk in development, S3 in production.

**Production v1**
- One EC2 instance running Docker Compose. Use an x86 type (e.g. `t3`), not ARM `t4g`, because the PostGIS image is amd64-only.
- S3 and CloudFront for the frontend and photos
- Cloudflare DNS for both domains. Records pointing at CloudFront are **DNS only** (gray cloud), never proxied, to avoid two CDNs.
- ACM certificate in us-east-1 for CloudFront, validated with a DNS record added in Cloudflare
- Nightly database backups to S3, plus scheduled EBS snapshots of the instance's disk
- CloudWatch logs and Sentry

**CI** (GitHub Actions, on every push and pull request, with no `paths` filters so required checks always report)
- `backend.yml`: `ruff check`, `ruff format --check`, `mypy`, `pytest`
- `frontend.yml`: `npm ci`, `npm run lint`, `npm run build`

**Class deployment (exists now).** `infra/` and `.github/workflows/deploy.yml` were built for the CIS4930 DevOps course on the AWS Learner Lab: Terraform creates one EC2 instance, the image comes from GHCR, and each run deploys, smoke tests, then destroys. Setup is in `infra/README.md`. It is not the launch deploy model; the gaps are tracked in the USF-Guesser Infrastructure Design Doc.

**CD for launch** (phase 4, on merge to main)
- Build images, push them to ECR, then deploy through SSM: run `alembic upgrade head`, then `docker compose pull && docker compose up -d`.
- Frontend: build, sync to S3, invalidate the CloudFront cache.

**AWS account:** create it in **late December**. New accounts on the Free plan get up to $200 in credits but expire after 6 months, so a late-December start covers launch and the whole spring semester. Turn on MFA and set a $10 budget alert right away.

**Later:** move to RDS and ECS once traffic justifies it, and move photo processing to an S3-triggered Lambda function.

---

## 11. Repo layout

```
USF-Guesser/
├── README.md
├── DESIGN.md
├── CONTRIBUTING.md        # setup and workflow for collaborators
├── LICENSE
├── .env.example
├── docker-compose.yaml
├── .github/workflows/
│   ├── backend.yml
│   ├── frontend.yml
│   └── deploy.yml     # class deploy: build, apply, smoke test, destroy
├── backend/
│   ├── pyproject.toml
│   ├── uv.lock
│   ├── Dockerfile
│   ├── alembic.ini
│   ├── alembic/           # env.py and versions/ (migrations)
│   ├── app/
│   │   ├── main.py        # creates the app and includes routers
│   │   ├── config.py      # settings from environment variables
│   │   ├── db.py          # engine and sessions
│   │   ├── routers/       # thin HTTP endpoints
│   │   ├── services/      # game logic: scoring, photo selection
│   │   ├── models/        # SQLAlchemy models, one file per table
│   │   ├── schemas/       # Pydantic request/response shapes
│   │   └── worker/        # background jobs
│   └── tests/
├── frontend/
│   ├── package.json
│   └── src/
│       ├── api/           # all calls to the backend
│       ├── components/
│       ├── pages/
│       └── types/
└── infra/                 # Terraform, prod compose file, test.sh
```

---

## 12. Conventions

**Git and GitHub**
- One GitHub Issue per task, tracked on the GitHub Projects board.
- One branch per issue: `feature/short-name` or `fix/short-name`.
- Pull requests link their issue, need 1 review plus green CI, and are squash-merged.
- Commit messages follow Conventional Commits: `feat:`, `fix:`, `chore:`, `ci:`, `docs:`, `test:`.

**Python**
- Ruff with rules `E, F, I, B, UP`; Black-style formatting with `ruff format`.
- mypy strict mode, with type hints everywhere, tests included.
- Routers stay thin; logic goes in `services/`.
- Tests run against a real Postgres database, not mocks.

**TypeScript**
- Strict TypeScript and ESLint.

**API**
- Lowercase, plural, hyphenated paths. Use HTTP methods for actions, not verbs in the path.

**Dependencies**
- Add with `uv add` or `npm install`, and commit the lockfiles.
- Explain any new dependency in the pull request.

---

## 13. Dev setup

The full step-by-step guide for new collaborators is in [CONTRIBUTING.md](CONTRIBUTING.md). Quick reference:

**Backend** (from `backend/`)
```
uv sync
uv run uvicorn app.main:app --reload    # http://localhost:8000, docs at /docs
uv run pytest
uv run ruff check . && uv run ruff format --check . && uv run mypy app tests
```

**Frontend** (from `frontend/`)
```
npm install
npm run dev        # http://localhost:5173
npm run lint && npm run build
```

**Everything** (from the repo root)
```
cp .env.example .env    # then fill in your own values
docker compose up --build
curl localhost:8000/api/health
```
To run uvicorn outside Docker, set `DATABASE_URL` with `localhost` instead of `db` as the host.

---

## 14. Working with AI assistants

**This is a learning project.** If you're an AI assistant reading this doc:

- **Teach, don't just do.** Explain concepts, give hints and skeletons with blanks, and review code the contributor wrote. Only write complete features when explicitly asked.
- **Follow this doc.** Use the stack, data model, API shape, and conventions above. If you think a design decision is wrong, say so and explain why. Don't silently change it.
- **Don't add dependencies or change the architecture** without flagging it for discussion first.
- **Keep changes small** and scoped to one issue, so each pull request is easy to review.
- Remind contributors to run lint, type checks, and tests before pushing.

---

## 15. Tasks

Tags: **[BE]** backend, **[FE]** frontend, **[INFRA]** infrastructure, **[CONTENT]** photos and copy. Each task should become a GitHub Issue.

### Phase 0: Foundation (now through mid-December)
- [x] [INFRA] Repo, license, `.gitignore`
- [x] [BE] Backend project with uv
- [x] [BE] `/health` endpoint and test
- [x] [BE] Ruff and mypy configured
- [x] [INFRA] Backend CI workflow
- [x] [FE] Frontend scaffold (Vite React + TypeScript)
- [x] [INFRA] Frontend CI workflow running green
- [x] [INFRA] Remove `paths` filters from both workflows; make both checks required in the ruleset
- [x] [BE] Swap `httpx` for `httpx2` in dev dependencies
- [x] [BE] mypy strict mode; type-check `tests/` in CI
- [x] [FE] Install Tailwind, React Router, and react-leaflet
- [x] [BE] Backend Dockerfile
- [x] [INFRA] `docker-compose.yaml` with API, PostGIS database, and Redis
- [x] [BE] Settings with pydantic-settings and a database session; `/api/health` checks the database
- [x] [BE] Alembic setup and migrations for all tables in section 5
- [x] [BE] Seed script: USF Tampa campus with its boundary polygon
- [ ] [BE] PostGIS distance query with a database-backed test; PostGIS service container in CI
- [ ] [CONTENT] Take 100–200 campus photos with locations, tagged easy, medium, or hard
- [x] [FE] Choose a map tile provider and get an API key
- [x] [CONTENT] Pick the final name and buy domains (usfguessr.com, usfguesser.com)

### Phase 1: Core game (winter break, weeks 1–2)
- [ ] [BE] Scoring function with unit tests (perfect, close, far, and cutoff cases)
- [ ] [BE] Storage interface: local disk in development, S3 in production
- [ ] [BE] Photo import script: local photo folder to storage plus database rows; can mark photos for the unlimited pool (starter split)
- [ ] [BE] Guest ID cookie middleware
- [ ] [BE] Daily challenge selection logic (daily pool rules, including the 60-day fallback)
- [ ] [BE] Game and guess endpoints: create each round when it starts, keep true locations hidden until each guess
- [ ] [FE] `GuessMap` component: campus map with click-to-place pin
- [ ] [FE] `PhotoViewer` component
- [ ] [FE] Play page connected to the API
- [ ] [FE] `RoundResult`: both pins, the line between them, distance, and score
- [ ] [FE] `FinalResult` with share text
- [ ] [FE] Mobile layout, plus the first-visit hint
- [ ] [FE] Site footer with non-affiliation disclaimer
- [ ] [BE] Unlimited mode (serves only the unlimited pool)

### Phase 2: Accounts and leaderboard (weeks 2–3)
- [ ] [BE] Google sign-in with Authlib, the users table, and session cookies
- [ ] [BE] Claim guest games on sign-in
- [ ] [BE] `/api/me` with stats and streak
- [ ] [BE] Daily leaderboard endpoint, including the player's would-be rank
- [ ] [FE] Leaderboard page with the guest placeholder row
- [ ] [FE] `SignInBanner` on the final results, leaderboard, and streak screens
- [ ] [BE] Streak calculation

### Phase 3: Submissions and moderation (week 3)
- [ ] [BE] Presigned upload endpoint with size and type limits
- [ ] [FE] Submit page: upload a photo and drop a pin
- [ ] [BE] Redis and RQ worker in Docker Compose
- [ ] [BE] `process_submission` job: HEIC decoding, metadata read and strip, resizing, duplicate and blur checks, GPS and boundary checks
- [ ] [BE] Admin approve and reject endpoints
- [ ] [FE] Admin review queue page
- [ ] [BE] Nightly `pick_daily_challenge` job
- [ ] [BE] Rate limiting on guesses and uploads

### Phase 4: Deploy (week 4)
- [ ] [INFRA] Create the AWS account (late December): MFA, a $10 budget alert, and an IAM user for daily use
- [ ] [INFRA] Terraform: state bucket, photo and frontend buckets, CloudFront, EC2, security groups, IAM roles, ACM
- [ ] [INFRA] Production Docker Compose file and secrets
- [ ] [INFRA] CD workflow with OIDC
- [ ] [INFRA] Nightly database backups to S3 and scheduled EBS snapshots
- [ ] [INFRA] Sentry and CloudWatch logs
- [ ] [INFRA] Domain and HTTPS: Cloudflare DNS records (DNS only) to CloudFront, ACM validation record
- [ ] [INFRA] Redirect usfguesser.com to usfguessr.com (proxied placeholder records plus a 301 Redirect Rule)

### Phase 5: Launch (first week of spring semester)
- [ ] [CONTENT] Playtest with friends; tune the scoring curve
- [ ] [CONTENT] README with a demo GIF and architecture diagram
- [ ] [CONTENT] Submission rules and privacy page
- [ ] [CONTENT] Launch posts: r/USF, club Discords, International Student Services
- [ ] [INFRA] Monitor errors and AWS costs

### Backlog (after launch)
- Multiple campuses, then a USF vs. UCF rivalry mode
- Indoor rounds with floor guessing
- Automatic difficulty from player data
- Place recognition embeddings for duplicate and difficulty detection
- Move photo processing to an S3-triggered Lambda
- Move to RDS and ECS
- Archive of past daily challenges
- Microsoft sign-in

---

## 16. Ownership

Not assigned yet. Areas to split:
1. **Frontend game UI:** phase 1 and 2 frontend tasks
2. **Backend game API:** phase 1 and 2 backend tasks
3. **Submissions and worker:** phase 3
4. **Infrastructure and deployment:** phase 4

Jordan owns infrastructure, reviews all pull requests, and covers any area left unassigned.

## 17. Decisions

**Map tiles: CARTO basemaps, Voyager style (decided Dec 2026)**
- Raster tiles in Leaflet: `https://basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png?key=...`. `{r}` serves `@2x` tiles on high-density screens.
- Why: free up to 5 million tile requests a month with no account, commercial use allowed on the free key, and raster tiles that work with react-leaflet.
- Rejected: MapTiler and Stadia Maps free tiers are non-commercial only, and MapTiler's free tier stops serving when its monthly quota runs out.
- Keys: CARTO requires `localhost` on its own key. The dev key is restricted to `localhost` and lives in `frontend/.env.local` (documented in `frontend/.env.example`). The prod key is restricted to `usfguessr.com` and `www.usfguessr.com`.
- **Phase 4:** Vite bakes `VITE_` variables into the bundle at build time, so the deploy workflow needs the prod key as a GitHub Actions secret passed as `VITE_CARTO_KEY` to `npm run build`.
- Attribution must show OpenStreetMap contributors and CARTO.
- Later: try `voyager_labels_under` once `GuessMap` has pins; `_nolabels` styles could be a harder difficulty. Vector tiles with MapLibre are the option if we want full style control.

### Still open
- Scoring curve constants (after playtesting)
- How many photos to launch with
