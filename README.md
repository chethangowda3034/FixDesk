# FixDesk: milestone 1
A small helpdesk for campus IT issues. Create a ticket, list it and move it from **Open → In Progress → Resolved**. Use fictional tickets only. This app deliberately has no login or role checks yet; keep it local and do not expose it to the internet.

## Run it on Windows
Extract the ZIP, open PowerShell in the FixDesk folder (the one with `compose.yaml`) and choose one path.

### PostgreSQL path (the intended stack)
Start Docker Desktop, then run:
```powershell
docker compose up --build -d --wait
```
Open http://127.0.0.1:8000/. Create a ticket called “Wi-Fi isn’t working in Lab 3” with a fictional description, then use its two status buttons to resolve it.

To check persistence, run `docker compose down` and then `docker compose up -d --wait`. Reload the page. Your resolved ticket should still be there. The named PostgreSQL volume stores the data. Do not add `--volumes` unless you intend to delete the local demo data. PostgreSQL is not exposed on a host port. The password in Compose is local demo-only.

### Python-only path (no Docker yet)
Use Python 3.12 (and the same local port). Stop the Compose app first if it is running.
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m uvicorn app.main:app
```
If `py` is unavailable but `python --version` reports Python 3.12, use `python -m venv .venv` instead. This mode stores data in `fixdesk.db`. It does not copy tickets to PostgreSQL when you switch. Stop with Ctrl+C.

## System design

```text
  Student / helpdesk operator
               |
     Browser form + ticket list
               | same-origin JSON requests
               v
       FastAPI (one process)
       validates input + status transitions
               | parameterized SQL
               v
       PostgreSQL (separate container)
               |
        Named data volume
```

One app serves both the page and the JSON API. This is a small modular design, not microservices: there is one backend to run and one database to persist. Each ticket has an ID, title, description, status and UTC creation time. The API enforces the ordered transitions even if someone bypasses the UI.

| Route | Purpose |
|---|---|
| GET / | Open the helpdesk |
| GET /docs | Try the API interactively |
| POST /api/tickets | Validate and create an open ticket |
| GET /api/tickets | List up to 100 recent tickets |
| PATCH /api/tickets/{id}/status | Advance a ticket by one step |
| GET /health | Check the API process replies |
| GET /ready | Check that the database and ticket table are reachable |

## CI now, delivery next

```text
  THIS MILESTONE
  PR / push to main → unit/API tests → build Compose stack
                   → run a real PostgreSQL ticket workflow
                   → recreate containers and verify data remains

  NEXT MILESTONE
  green CI on main → publish commit-SHA image to GHCR
                   → deploy selected image to private Ubuntu
                   → check /health and /ready → keep or roll back
```

The CI workflow is in `.github/workflows/ci.yml`. Push the extracted project into a private GitHub repository with the workflow at the repo root. On a push to `main` or a pull request, open **Actions → FixDesk CI** to view the run. No repository, registry image, or deployment is created by downloading this archive.

Milestone 1 is demonstrated when a ticket survives a local Compose restart and GitHub Actions shows green. Registry publishing, deployment, uptime alerts and rollback are not yet implemented. Before using real records, add authentication/authorization, secret management, database migrations and backup/restore.

### References
- [FastAPI test client](https://fastapi.tiangolo.com/tutorial/testing/)
- [Docker Compose startup order](https://docs.docker.com/compose/how-tos/startup-order/)
- [GitHub Actions: building and testing Python](https://docs.github.com/en/actions/tutorials/build-and-test-code/python)
