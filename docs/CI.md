# Continuous integration

The [CI workflow](../.github/workflows/ci.yml) runs on pushes to main,
pull requests targeting main, and manual dispatch from the Actions tab.
It does not deploy the application or modify the GitHub Pages deployment.

| Job | Validation |
|---|---|
| Backend and migrations | Python 3.11, development requirements, pip check, fresh PostgreSQL 18 migrations, Alembic schema check and full pytest suite |
| Frontend tests | Node.js 24 and all frontend automated tests |
| Docker Compose smoke test | Build both application images, start all three services, check backend and bridge health, verify migrations and installed dependencies |

Jobs use temporary GitHub-hosted Linux runners. The backend job has a fresh
PostgreSQL service database named servicenow_ci and the Compose job has its own
fresh Docker volume. The workflow uses generated local secrets and dummy
integration credentials, not the developer's .env, database, or live external
services. The guarded backend test runner checks the database target and
blocks non-local Python socket connections during tests.

The Compose job removes its own temporary volume even when a test fails.
Do not copy that destructive cleanup command to an existing local Docker
project whose database you want to keep.

## Review a result

Open the Actions tab in GitHub, select CI, and open the relevant run. A failed
job identifies the failing step and includes its logs. Review all three jobs
on a pull request before merging. Branch-protection rules can require these
checks after their first successful run.

The checks validate builds, schema consistency and behavior. They are not a
production deployment or an image vulnerability audit; see the
[Docker guide](DOCKER.md) for the remaining base-image security findings.
