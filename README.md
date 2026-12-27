# AMG Tracker

A personal metal album catalog with AngryMetalGuy reviews, ratings, live search,
and Apple Music integration. The application uses a Vue 3 frontend, a FastAPI
backend, and PostgreSQL for album, review, and song data.

## Features

- Search band names and album titles as you type (250 ms debounce)
- Filter by release year, minimum rating, and Apple Music availability
- Browse compact album cards and load more results as you scroll
- Scrape new reviews and enrich albums with Apple Music metadata
- View album details and add albums to Apple Music playlists

## Local development

Prerequisites: Python 3.12, Node.js/npm, and a running PostgreSQL instance.
Apple Music features require your own developer credentials and, for user-library
operations, a Music User Token.

From the project root:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
npm ci
npm --prefix frontend ci
cp .env.example .env
```

Both npm installs are needed: the frontend currently resolves some shared
Font Awesome dependencies from the root package.

Create a PostgreSQL database named `metal_albums_db` (or choose another name)
and set the matching credentials in `.env`. The backend creates missing tables
on startup; an existing catalog must be restored separately.

```bash
./restart_servers.sh
```

Open http://127.0.0.1:5173/ for the app. The API runs on port 8080, with API
documentation at http://127.0.0.1:8080/docs. Development logs are written to
`backend/server.log` and `frontend/client.log`.

To stop the development servers:

```bash
./kill_servers.sh
```

The restart script runs development servers with automatic reload. It is not a
production service configuration.

## Validation

```bash
venv/bin/python -m unittest discover -s tests -p test_album_search.py
npm --prefix frontend test -- --runInBand
npm --prefix frontend run build
```

The search tests use an isolated in-memory database. The frontend build is
written to the ignored `frontend/dist/` directory.

## Configuration and data

Copy `.env.example` to `.env` and supply your own values. Never commit `.env`,
Apple Music private keys, user tokens, or AWS credentials. The generated
`musickit_token.html` page is also local-only because it contains a developer
token; `backend/api/setup_apple_music.py` can generate it when needed.

This repository contains application source and dependency manifests. Album
records, downloaded artwork (`covers/`), database backups, and scraped sample
pages are excluded. Existing catalog data and artwork will be transferred
separately to S3 as part of the planned EC2 migration. S3 storage and production
EC2 deployment are not configured by this repository yet.

`VITE_API_URL` is an optional build-time setting for the browser-facing API
address. The local default is `http://localhost:8080`. Set it in the frontend
build environment when deploying to another host.

## Project layout

- `frontend/src/`: Vue application, album views, and state management
- `backend/api/`: FastAPI routes and music-service integrations
- `backend/scrapers/`: Scrapy spider and ingestion pipeline
- `src/db/`: SQLAlchemy models and PostgreSQL access
- `tests/`: backend regression tests

Older diagnostic and migration scripts remain in the repository for reference;
this README describes the current development startup flow.
