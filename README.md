# AMG Tracker

Vue catalog and FastAPI service backed by **append-only Parquet datasets in S3**.
DuckDB runs in memory and queries S3 directly: there is no persistent local
catalog database. The app preserves search, a 250 ms debounce, rating/year/Apple
Music filters, incremental loading, album details, and artwork.

## Storage and publication

The private bucket configured by `AMG_BUCKET` in `AWS_REGION` holds:

- `snapshots/2026-12-27T150348Z/`: original verified JSON, PostgreSQL fallback,
  and artwork. Never modify or expire this prefix.
- `catalog/tables/<table>/<change-id>.parquet`: initial import, then **only new
  or changed rows**. Each row carries `_revision` and `_deleted`. DuckDB resolves
  the highest revision per ID (or composite relationship key). Identical reruns
  upload no data. Portable JSON change files accompany each Parquet change.
- `catalog/current.json`: atomic pointer/manifest listing shared data files.
- `catalog/manifests/`: restore points containing metadata, not copies of data.
  Keep 30 days plus the current manifest; retain shared data fragments.
- `artwork/covers/`: content-addressed new artwork. Existing artwork is served
  directly from the original snapshot through short-lived signed URLs.
- `operations/events/` and `operations/latest.json`: update outcomes and failures,
  surfaced in the app's status bar.

Each catalog writer serializes its own mutations. It builds a temporary **in-memory**
staging catalog, validates references and IDs, exports only changed rows, checks
uploaded checksums and remote counts, and conditionally updates the manifest
using its prior ETag. A stale writer cannot replace another writer's publication.
Independent worker and administrator writes use conditional S3 publication to reject
conflicting updates. Readers see a complete version; failed uploads leave the last published version
available. Temporary export files are removed after upload. The JSON migration
checks every typed value against the source and preserves all columns, including
`bandcamp_url`. Schema changes must increment and explicitly migrate
`src/db/schema.py`; the historical Alembic marker is reference data only.

## Deployment

Production URL: https://amgtracker.toplines.app

- Nginx serves the built frontend and proxies `/api/` to `127.0.0.1:8016`.
- `/api/internal/` is blocked at Nginx and also requires an internal bearer token.
- systemd runs `amgtracker`, `amgtracker-dagster`, and `amgtracker-dagster-web`.
- App code is root-owned under `/opt/amgtracker/releases/<commit>` with a
  `current` symlink for the site and an independent `orchestration` symlink for
  workers. The locked Python runtime is `/opt/amgtracker/venv`.
- Secrets are root-readable in `/etc/amgtracker/amgtracker.env`; the private
  Apple key is readable by the dedicated service group only. No secrets are
  included in frontend assets, Git, or S3 catalog files.
- Optional YouTube search key lives in `/etc/amgtracker/youtube.env` as
  `YOUTUBE_API_KEY=...`, readable only by root. The album page searches on
  demand; without the key it still offers a YouTube search link.
- AWS access uses the existing EC2 instance role with an AMG-specific inline
  policy restricted to the required bucket paths.
- Dagster admin binds only to `127.0.0.1:3016`; use an SSH tunnel to access it.
- Dagster's own SQLite scheduling/run metadata lives under
  `/var/lib/amgtracker-dagster`. It is orchestration state, not catalog data.
  Run-status sensors use SQLite’s online backup API and upload a verified
  recovery archive to `operations/dagster/latest.tar.gz` in S3.

Prepare dependencies and validate:

```sh
python3 -m venv venv
venv/bin/pip install -r requirements.lock
npm --prefix frontend ci
venv/bin/python -m unittest discover -s tests
npm --prefix frontend test -- --runInBand
npm --prefix frontend run build
```

Install DuckDB `httpfs` with the exact runtime version before provisioning the
service; copy its extensions into the release. `deploy/install.sh` deploys a
clean committed build, checks API health, and rolls the code pointer back if
startup fails. The default `deploy/install.sh site` touches only the site.
Use `deploy/install.sh orchestration` separately to update Dagster; it refuses
to restart while workers are active. The services have no systemd dependency
on each other. Dagster has lower CPU priority and bounded memory. Both still
share the existing EC2 host, so host outages affect both. It preserves Certbot's existing Nginx TLS configuration. Initial
setup also provisions the service user, protected environment, runtime, DNS A
record, and a Let's Encrypt certificate. Run `certbot renew --dry-run` to test
renewal. Do not expose a Vite dev server.

Legacy root-level PostgreSQL diagnostic scripts and `backend/run_scrapers.py`
are historical, unsupported entry points. Production ingestion runs through
`backend.jobs`; it never imports the old direct database pipeline.

## Daily updates and failures

Default: **6:00 a.m. America/Los_Angeles**, configurable with `AMG_DAILY_CRON`.
The enabled Dagster schedule starts at the newest Angry Metal Guy review date
already in the catalog, inclusive, with up to 10 review-list pages
(`AMG_SCRAPE_PAGES`). An empty catalog starts with a three-day window. Failed
runs do not advance the cutoff. Reaching the page limit before the cutoff fails
the run instead of publishing an incomplete result. Scrapy obeys robots.txt, uses bounded
retries and a per-domain delay, and rejects incomplete crawls. Album/review/song
IDs are stable, and reruns update rather than duplicate records. Apple catalog
enrichment needs only developer credentials; missing enrichment does not discard
otherwise valid reviews. New artwork is uploaded to S3 before catalog publication.

Dagster allows one queued run at a time, and a shared OS file lock prevents
manual/daily overlap. Failed operations retry twice at 60-second intervals.
Failure notices are written to S3 and displayed in the app; if S3 itself is down,
Dagster/systemd logs remain available and the app reports unavailable status.
Services are enabled at boot and restart on failure.

A signed-in administrator requests an update by sending a small message to SQS through
`POST /api/scrape` (202 Accepted). The web process never imports Dagster, reads
its state, launches a worker, or calls its admin API. The enabled
`review_request_sensor` polls every 30 seconds and submits a run with a stable
request key. It acknowledges a message only on a later delivery after the run
is durably recorded; replay cannot create a second run for that request.

Workers scrape and enrich metadata, then query and append directly to S3 using
an in-memory DuckDB connection. They do not call the website. The site discovers
published changes on its next catalog refresh. S3 holds datasets and results;
SQS contains only small job requests. Stopping Dagster leaves browsing and
request submission available; requests wait in SQS for up to 14 days. Messages
that repeatedly cannot be consumed move to a dead-letter queue for inspection.

Provision the encrypted standard queue and dead-letter queue with
`deploy/provision-review-queue.py --role <instance-role> --apply`; without
`--apply` the script only prints the resource plan. Store the resulting queue
URL as `AMG_REVIEW_QUEUE_URL` in the protected service environment. The instance
role needs SendMessage, ReceiveMessage, DeleteMessage, and GetQueueAttributes
only on that queue. No public queue policy is installed. Polling every 30
seconds is approximately 86,400 receive requests per 30-day month, before
message sends and acknowledgments.

For CLI operation, load the protected service environment and run
`python -m backend.run_daily` as the service user with its `DAGSTER_HOME`.
Never launch the legacy scraper writer.

## Apple Music and administrator access

The server signs one-hour developer tokens and renews them before expiration.
The browser checks token expiry before using MusicKit and renews configuration
without revoking the saved Apple session. Keep `Referrer-Policy` set to
`strict-origin-when-cross-origin`: Apple’s authorization popup needs the site
origin to return authorization. `same-origin` and `no-referrer` suppress it.
Any visitor can use **Connect Apple Music** on the deployed HTTPS origin;
administrator sign-in is only for catalog management and requesting review updates.
Apple handles consent; MusicKit manages the user's authorization in the browser.
On page load, the app silently restores MusicKit’s saved
authorization and validates it with a read-only account request. All views in that browser share
the same connection state. Different browser profiles can connect different
Apple accounts; each personal request uses only that visitor’s token. Admin sign-out preserves Apple authorization; only
Disconnect Apple Music revokes it.

Personal requests carry that browser's Music User Token, never a global administrator
token or a token committed to disk. Revoked/expired authorization produces a
reconnect prompt. The catalog remains usable while disconnected.

There is one administrator, authenticated with the configured admin password.
Apple Music sign-in grants no administrator privileges. The admin password,
signing secret, and ingestion token are independently generated.
The administrator cookie is Secure, HttpOnly, SameSite=Strict, and is remembered for 30 days, renewed on each app visit;
write requests additionally require the app's Origin. Login is rate-limited.
Retrieve the administrator password locally from the protected service environment;
do not put it in a URL, Git, or catalog backup.

Developer key rotation: provision the replacement key and IDs securely, restart
`amgtracker`, then test `/api/apple-music/test` from the administrator session. User
reauthorization uses Disconnect/Connect Apple Music. Playlist/library mutations
must be explicitly initiated by the signed-in Apple Music user; deployment verification does not
silently modify personal music data.

## Recovery

Every successful publication already is a consistent S3 restore point. To verify
recovery, load a historical manifest into a separate in-memory DuckDB connection,
validate checksums and all six table counts, and compare IDs/relationships. No
live database file is copied. Restore by conditionally replacing
`catalog/current.json` with a validated historical manifest, then restart the
API (or wait for its 30-second refresh). Avoid simultaneous ingestion during
rollback. The preserved original JSON can bootstrap a fresh destination with
`python -m src.db.storage <snapshot-folder>`; it refuses to overwrite an existing
catalog. PostgreSQL is never required for the JSON import.
