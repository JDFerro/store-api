# Store API

REST + GraphQL API for an online store on PostgreSQL, secured with JWT authentication,
role-based access control (RBAC) and OWASP protections. It is tested (pytest, coverage gate),
built by CI (GitHub Actions) and runs with a single command in Docker.

| | |
|---|---|
| Stack | Python 3.11+, FastAPI, Strawberry GraphQL, PostgreSQL 16, psycopg2, bcrypt, PyJWT |
| Docs | Swagger UI at `/docs`, Swagger document at `/swagger.json`, GraphiQL at `/graphql` |
| Architecture | Layered: API → services → repositories → PostgreSQL. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |

## Project layout

```
app/
  main.py              application factory (middleware, error mapping, routers, GraphQL)
  config.py            settings; secrets are required and never have defaults
  container.py         composition root (dependency wiring)
  database.py          PostgreSQL connection pool
  cli.py               operational commands (init-db, init-auth, seed-demo-users)
  domain/              entities and domain errors (no framework imports)
  repositories/        SQL access, one class per aggregate
  services/            business rules and use cases
  security/            bcrypt, JWT, login rate limiter
  api/                 HTTP layer: routers, schemas, dependencies
  graphql/             GraphQL schema (same services, same security)
db/init/               01_schema.sql, 02_seed.sql, 03_auth.sql
tests/unit/            services and security with in-memory fakes (no database)
tests/integration/     full HTTP/GraphQL tests against a real PostgreSQL
scripts/               export_swagger.py, generate_secrets.py
docker/                container entrypoint
```

## Configuration and secrets

All configuration comes from the environment. **Secrets have no default**: the application
refuses to start without `DB_PASSWORD` and `JWT_SECRET` (at least 32 characters), and they are
held in `SecretStr`, so they never appear in logs or tracebacks.

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `DB_PASSWORD` | yes | – | PostgreSQL password |
| `JWT_SECRET` | yes | – | Key that signs the access tokens (≥ 32 chars) |
| `DB_HOST` / `DB_PORT` / `DB_NAME` / `DB_USER` | no | `localhost` / `5432` / `tienda` / `postgres` | Connection |
| `ENVIRONMENT` | no | `development` | `development`, `test` or `production` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | no | `15` | Token lifetime |
| `CORS_ORIGINS` | no | localhost:3000 | JSON list of allowed browser origins |
| `SEED_DEMO_USERS` | no | `false` | Create demo accounts at container start (never in production) |

Where the values come from, highest priority first: explicit arguments, environment variables,
a local `.env` file (git-ignored; copy `.env.example`), Docker/Kubernetes secrets in `/run/secrets`.

> Why not "encrypt" the password in the code? The decryption key would have to live next to it,
> so nothing would be gained. The professional approach is to keep secrets **out** of the code
> and the repository, and inject them at runtime.

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
copy .env.example .env          # then edit .env: DB_PASSWORD and JWT_SECRET
```

Database, two options:

```powershell
# A) You already have the 'tienda' database: only add the users table and demo accounts
python -m app.cli init-auth
python -m app.cli seed-demo-users

# B) Start from an empty database (DESTRUCTIVE: recreates all tables with sample data)
python -m app.cli init-db --yes
python -m app.cli seed-demo-users
```

```powershell
uvicorn app.main:create_app --factory --reload
```

Demo accounts (development only): `admin / Admin123!`, `juan / Customer123!` (customer 1),
`maria / Customer456!` (customer 2).

## Run with Docker

```powershell
python scripts/generate_secrets.py   # once: random secrets in ./secrets (git-ignored)
docker compose up --build
```

API on http://127.0.0.1:8000, PostgreSQL on `127.0.0.1:5433` (it does not clash with a local
PostgreSQL on 5432). Schema and sample data load automatically the first time. Secrets reach the
containers as files in `/run/secrets`. To start over: `docker compose down -v`.

## Tests, lint and coverage

```powershell
pytest --cov --cov-fail-under=70
ruff check . ; ruff format --check .
```

Integration tests use a dedicated database named `<DB_NAME>_test`, dropped and recreated each
session; your development data is never touched. The role in `DB_USER` needs `CREATEDB`.

## Continuous integration

`.github/workflows/ci.yml` runs on every push and pull request: **lint → tests (PostgreSQL service,
coverage gate 70 %) → Docker stack smoke test**. Add one repository secret, `CI_DB_PASSWORD`
(Settings → Secrets and variables → Actions), with any random value.

## API summary

| Method | Path | Access |
|---|---|---|
| POST | `/api/v1/auth/register`, `/api/v1/auth/login` | public |
| GET | `/api/v1/auth/me` | authenticated |
| GET | `/api/v1/categories`, `/api/v1/products`, `/api/v1/products/{id}` | authenticated |
| POST, PATCH, DELETE | `/api/v1/products`, `/api/v1/products/{id}` | admin |
| GET | `/api/v1/orders`, `/api/v1/orders/{id}` | owner or admin (foreign order → 404) |
| GET | `/api/v1/admin/users` | admin |
| GET | `/health/live`, `/health/ready` | public |
| POST | `/graphql` | queries: authenticated; mutations: admin |

## Security controls

Bcrypt hashing · short-lived JWT with a fixed algorithm (blocks `alg: none`) · role re-read from
the database on every request · login rate limit (429) with a generic error · parameterized SQL
only · IDOR protection on orders · no `role` accepted at registration · CORS allow-list · security
headers · secrets outside the code · non-root container.

## Known limitations

- Login rate limiting is in-process; with several instances use a shared store (e.g. Redis).
- No refresh tokens or token revocation; tokens are valid until they expire.
- HS256 uses one shared key; use asymmetric signing (RS256) if several services verify tokens.
- HTTPS is expected to be terminated by a reverse proxy or the platform.
- Prices are exposed as floats; a production billing system should use fixed-point decimals.
- GraphQL has no query-depth limit and resolves nested fields with one query each (N+1);
  add a depth limit and DataLoader before exposing it publicly.
