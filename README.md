# FixDesk

FixDesk is a small campus IT helpdesk and a hands-on DevOps project. It tracks IT problems and demonstrates how to ship updates, detect a bad release, and recover without losing tickets.

**Example:** A student reports that Wi-Fi is down in Lab 3. FixDesk saves a ticket as **Open**. The helpdesk moves it to **In Progress** while investigating and **Resolved** once Wi-Fi works again. This is a local demo: the UI does not enforce separate student and staff roles.

## How it works

```text
Browser form          FastAPI                  PostgreSQL               Docker volume
app/index.html  --->  app/main.py  -- SQL -->  tickets table  -- disk -->  tickets_data
```

1. The form sends `POST /api/tickets` to FastAPI.
2. FastAPI validates the title and description, inserts the ticket as `open`, and returns it with an ID.
3. The page fetches `/api/tickets` to display recent tickets. The status button sends `PATCH /api/tickets/{id}/status`. The server enforces the allowed status transitions.

**Where things live:** The app image contains the code and dependencies. Environment variables hold configuration, including which image to run and how to connect to PostgreSQL. PostgreSQL stores tickets in the `tickets_data` volume. A new or rolled-back app connects to the **same database**. Switching images does not rewind ticket statuses. If the database itself is lost, restoring a backup is a separate operation.

## Repository guide

| File | What it does |
| --- | --- |
| [`app/index.html`](app/index.html) | Ticket form and status controls. JavaScript calls the API. |
| [`app/main.py`](app/main.py) | FastAPI routes, request validation, status rules, and database access. Start with `create_ticket()` to follow one request. |
| [`Dockerfile`](Dockerfile) | Builds the app image and carries its build version into the container. |
| [`compose.yaml`](compose.yaml) | Builds the app from local source and runs it with PostgreSQL for development. |
| [`compose.deploy.yaml`](compose.deploy.yaml) | Runs a published image against a persistent PostgreSQL volume on the local machine. |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Runs tests and publishes a Git commit-tagged image after a successful push to `main`. |
| [`tests/test_api.py`](tests/test_api.py) | Tests validation, status updates, readiness, persistence, and `/version`. |
| [`scripts/smoke.py`](scripts/smoke.py) | Exercises the live Docker/PostgreSQL stack, including ticket persistence after container recreation. |
| [`scripts/deploy.sh`](scripts/deploy.sh) | Tries a candidate image, checks readiness, and restores the previous image if needed. Saves the restart default only after a healthy deployment. |
| [`scripts/check-uptime.sh`](scripts/check-uptime.sh), [`ops/systemd/`](ops/systemd/) | Check readiness periodically and log downtime and recovery to the Ubuntu journal. |
| [`requirements.txt`](requirements.txt), [`requirements-test.txt`](requirements-test.txt), [`requirements-postgres.txt`](requirements-postgres.txt) | App, test, and PostgreSQL client dependencies. |

## From a commit to a running release

```text
Pull request or push to main → API tests + Docker/PostgreSQL smoke test
Passing push to main         → Publish image to GHCR using the commit SHA
Manual deploy on Ubuntu WSL  → Pull exact image → Check readiness
Ready                        → Keep the release and save it as the restart default
Not ready                    → Restore the previous app image; keep PostgreSQL running
```

| Endpoint | What it tells you |
| --- | --- |
| `/health` | FastAPI is responding. |
| `/ready` | FastAPI can reach PostgreSQL and query the ticket table in the deployment. |
| `/version` | The commit SHA baked into a CI-built image, or `dev` in an unversioned build. |
| `/docs` | Interactive API documentation. |

GitHub Actions automates testing and image publishing. Deployment is started manually on Ubuntu WSL. This repository is public, but the deployed app is local and listens on loopback only.

## Run it locally

From the repository root, with Docker and Compose installed:

```sh
docker compose up --build -d --wait
```

Open <http://127.0.0.1:8000/>. This path uses PostgreSQL. For a Python-only run, use Python 3.12 and a virtual environment, install `requirements-test.txt`, then run:

```sh
python -m unittest discover -s tests -v
python -m uvicorn app.main:app
```

The Python-only path uses a local SQLite file by default. It does not share tickets with the PostgreSQL deployment.

### Deploy a published image

On Ubuntu or Ubuntu WSL, create `~/.fixdesk-deploy.env` with permissions `600`. Put a published image reference in `FIXDESK_IMAGE` and a random hex password in `FIXDESK_DB_PASSWORD` (generate one locally with `openssl rand -hex 24`). Keep this file outside Git. Authenticate with read-only registry access if required by the image's visibility.

```bash
sudo docker compose --env-file "$HOME/.fixdesk-deploy.env" -f compose.deploy.yaml up -d --wait
curl -fsS http://127.0.0.1:8080/ready
curl -fsS http://127.0.0.1:8080/version
```

Open <http://127.0.0.1:8080/> and use fictional tickets. Once a healthy baseline is running, deploy another published version with `bash scripts/deploy.sh IMAGE` (`IMAGE` is the full GHCR image reference). The script exits with `1` if a candidate fails and the previous image is successfully restored.

### Install the local readiness monitor

On Ubuntu with systemd enabled:

```bash
sudo install -m 0755 scripts/check-uptime.sh /usr/local/bin/fixdesk-check-uptime
sudo install -m 0644 ops/systemd/fixdesk-monitor.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now fixdesk-monitor.timer
sudo journalctl -u fixdesk-monitor.service --no-pager
```

The timer checks readiness roughly every 30 seconds and logs state changes. On WSL, this works while the distribution is running. It is not external monitoring or email alerting.

## What we verified

- Seven API tests passed on Windows; GitHub Actions also ran a Docker/PostgreSQL smoke test.
- A published image deployed on Ubuntu WSL, and `/version` matched its Git commit tag.
- A deliberately broken image failed readiness. The script rolled back, kept the restart default on the healthy release, and ticket #1 was still there.
- The monitor logged both downtime and recovery.
- A `pg_dump` backup restored into a separate PostgreSQL test database; the restored copy contained the same ticket and status.

FixDesk is a learning demo, not a production helpdesk. It does not implement login or role-based access. Keep it local, use fictional data, and never commit database dumps or credentials.
