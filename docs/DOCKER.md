# Local Docker Compose setup

The Docker stack is a separate, local development environment. It does not use
the host PostgreSQL database, copy the original .env into an image, or change
the existing three-terminal local startup. The default smoke configuration
contains generated local credentials and deliberately inactive external
integration credentials. It is not a production deployment configuration.

## Start

From the project root with Docker Desktop running:

```powershell
python scripts/init_docker_env.py
docker compose --env-file .env.docker config --quiet
docker compose --env-file .env.docker up -d --build --wait
docker compose --env-file .env.docker ps
```

Do not regenerate or delete .env.docker while keeping its PostgreSQL volume:
the database password is initialized when the volume is first created.

| Component | Address |
|---|---|
| Local workspace | http://127.0.0.1:5178 |
| FastAPI | http://127.0.0.1:8001 |
| Swagger | http://127.0.0.1:8001/docs |
| PostgreSQL | Internal service `db:5432` (not published) |

The backend automatically applies Alembic migrations before starting Uvicorn.
The backend image installs only runtime requirements. The frontend uses Node.js
without npm dependencies and its Docker-only mode accepts just the internal
backend origin. Browser host and origin checks remain enabled. Both published
ports are bound to host loopback.

## Validate

```powershell
Invoke-RestMethod http://127.0.0.1:8001/health
Invoke-RestMethod http://127.0.0.1:5178/bridge/api/v1/health
docker compose --env-file .env.docker exec backend python -m alembic current
docker compose --env-file .env.docker exec backend python -m alembic check
docker compose --env-file .env.docker exec backend python -m pip check
node --test frontend/test.mjs
```

For logs: `docker compose --env-file .env.docker logs --tail 100 backend`.
For normal stop: `docker compose --env-file .env.docker down`.
The named PostgreSQL volume remains intact on normal stop. Do not use
`down -v` unless you intentionally want to erase this Docker database.

## Enable integrations (optional)

Edit only the ignored .env.docker on your machine using your authorized
ServiceNow, Gemini and Resend settings. Do not commit or share credentials.
For a host Ollama instance reachable from Docker Desktop, configure
`OLLAMA_BASE_URL=http://host.docker.internal:11434`. The host service must
allow the relevant connection; do not expose it publicly. Problem Management
allowlists require user UUIDs from the new Docker database, not the host
database. The database starts empty and is not populated from your host.

If testing authorized ServiceNow callbacks, run ngrok on the host against
port 8001 (`ngrok http 8001`), then configure the companion application's
callback URL and matching webhook key deliberately. Do not expose the
frontend through ngrok. Verify external service credentials and use controlled
test records before sending writes. Health checks do not verify integrations.

Restart containers after editing .env.docker using the same compose up command.
The local non-Docker setup and its original .env remain supported.

## Image security status

Docker Scout reported 2 critical and 29 high-severity findings in the
backend image on 2 January 2027. These are separate from the project
requirements audit, which reported no known vulnerabilities.

This setup is intended for local development and demonstration.
Review and remediate image advisories before production deployment
or public exposure. No scanner findings have been suppressed.
