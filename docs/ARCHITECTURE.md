# Architecture

## Context

Starting point: a working API whose endpoints contained SQL, validation and authorization logic,
with a development default for the database password. Goals of the refactor:

1. Make the code testable without a database.
2. Make REST and GraphQL share exactly the same rules.
3. Keep secrets out of the code.
4. Make the environment reproducible (one command) and verifiable (CI).

## Structure: a layered modular monolith

```
            HTTP / GraphQL clients
                     │
        ┌────────────▼────────────┐
        │  api/  and  graphql/    │  protocol only: parse input, call a service, shape output
        └────────────┬────────────┘
        ┌────────────▼────────────┐
        │       services/         │  business rules, authorization decisions (e.g. order ownership)
        └────────────┬────────────┘
        ┌────────────▼────────────┐
        │     repositories/       │  SQL; returns domain entities
        └────────────┬────────────┘
                     │
                PostgreSQL

   domain/ (entities, errors) is used by every layer and imports nothing from them.
   container.py builds the object graph once, at start-up.
```

**Dependency rule:** dependencies point downwards only. `services` never import FastAPI or
psycopg2; `repositories` never know about HTTP. That is what allows 40+ unit tests to run in
milliseconds with in-memory fakes.

## Design patterns applied

| Pattern | Where | What it solves |
|---|---|---|
| **Repository** | `app/repositories/*` | Hides SQL behind intention-revealing methods (`get`, `list_page`, `create`). Services depend on behaviour, not on the database; tests swap in fakes (`tests/unit/fakes.py`). |
| **Service Layer** | `app/services/*` | One home for business rules. REST and GraphQL call the same `ProductService`, so a rule (price > 0, ownership of an order) cannot diverge between them. |
| **Dependency Injection / Composition Root** | `app/container.py`, FastAPI `Depends` | Collaborators arrive through constructors; nothing instantiates its own dependencies. Wiring happens in one place. |
| **Application Factory** | `app.main.create_app` | The app is built from explicit settings, so tests create isolated instances and nothing connects to a database at import time. |
| **Domain errors + central translation** | `app/domain/errors.py`, `app.main` | Services raise `NotFoundError`, `ConflictError`… without knowing HTTP. A single table maps categories to status codes. |

## Key decisions

**1. One process for REST and GraphQL.** Both are mounted in the same application, share one
connection pool, one JWT secret and the same services. Before, they ran as two processes whose
tokens only matched if two environment variables were identical.

**2. Secrets are required, external and opaque.** `DB_PASSWORD` and `JWT_SECRET` have no default,
are `SecretStr`, and are loaded from the environment, a git-ignored `.env`, or `/run/secrets`.
Docker Compose mounts them as files; CI reads them from GitHub secrets. Encrypting a secret
inside the code was rejected: the key would sit next to the ciphertext.

**3. Raw SQL with a pool instead of an ORM.** The schema is small and already modelled in SQL;
explicit, static, parameterized statements are easy to review for injection and performance.
Trade-off: no automatic migrations or relationship mapping. With a growing schema, adopt
SQLAlchemy and Alembic behind the same repository interfaces; services would not change.

**4. Authorization data is read from the database, not the token.** The token carries only the
subject. A role change or a deleted account therefore applies immediately instead of at token expiry.

**5. Ownership rules live in the service.** `OrderService.get_for` returns *not found* for another
customer's order, so the API does not reveal that the order exists (IDOR mitigation).

**6. Test strategy.**
- *Unit tests* (`tests/unit`): services and security with fakes: pure logic, no I/O.
- *Integration tests* (`tests/integration`): the real HTTP/GraphQL stack against a real PostgreSQL in a
  dedicated test database, rebuilt before every test.
- A coverage gate (70 %) in CI fails the build on regressions.

**7. Containers.** Non-root user, health check, secrets as files, database bound to localhost,
`depends_on: service_healthy` so the API starts only when PostgreSQL accepts connections.

## Monolith or microservices?

A modular monolith. One small domain, one team and one database do not justify the operational
cost of distributed services (network failures, distributed transactions, per-service deployment).
The layering keeps the option open: `auth` (accounts and tokens) is the natural first candidate to
extract, because it already depends only on `UserRepository` and `TokenService`.

## Trade-offs and next steps

- The in-memory login limiter is per process → Redis when running several instances.
- Add refresh tokens and revocation for stricter session control.
- Add a migration tool (Alembic) before the schema starts to change.
- Add structured (JSON) logging and request IDs, then metrics and tracing.
- Add a GraphQL depth limit and DataLoader before exposing GraphQL publicly.
