# Congo
A simulated e-commerce store, built as a learning project.
No real products or payments.

**Status:** the core backend works (catalog, cart, addresses, checkout, orders). The web frontend is next.

**Stack:** Python, FastAPI, SQLAlchemy, PostgreSQL, Keycloak, Docker Compose.

## Requirements
- Linux or WSL2
- Docker Engine with Compose
- [uv](https://docs.astral.sh/uv/)

## Setup
1. Copy the example settings, then replace every `change-me` value in `.env`:
   ```bash
   cp .env.example .env
   ```
2. Start PostgreSQL, then create the Keycloak user and database and the test database (first setup only):
   ```bash
   docker compose up -d --wait db
   KC_PW=$(grep '^KEYCLOAK_DB_PASSWORD=' .env | cut -d= -f2)
   docker compose exec db psql -U congo -d congo \
     -c "CREATE ROLE keycloak LOGIN PASSWORD '$KC_PW';" \
     -c "CREATE DATABASE keycloak OWNER keycloak;"
   docker compose exec db createdb -U congo congo_test
   docker compose up -d
   ```
3. Create the tables and add sample products:
   ```bash
   cd services/core
   uv sync
   uv run alembic upgrade head
   uv run python -m app.seed
   ```

## Run
From `services/core`:
```bash
uv run fastapi dev app/main.py
```
Open http://localhost:8000/docs (use `localhost`, not `127.0.0.1`).
Click **Authorize** and register a shopper. Docs require `DOCS_ENABLED=true`.

Test cards: `4242424242424242` (approved), `4000000000000002` (declined).

Ship a paid order:
```bash
uv run python -m app.ship <order-id>
```

## Test
From `services/core`:
```bash
uv run pytest
uv run ruff check
```

## Notes
- The Keycloak realm is imported from `keycloak/congo-realm.json` only if it doesn't already exist.
- Design decisions are in `docs/decisions.md`.