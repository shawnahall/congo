# Decisions
- Monorepo
- Backend: Python, FastAPI (Django for one later service)
- Database: PostgreSQL, SQLAlchemy, Alembic
- Frontend: Next.js, TypeScript
- Tools: uv, mise, pnpm
- Later: MongoDB (maybe reviews), Fastify + Prisma (maybe notifications)
- Database access: sync SQLAlchemy with Psycopg 3; load test later to evaluate async
- IDs: UUIDv7
- Saved addresses from the start; each order keeps its own copy
- created_at and modified_at on every table
- Later: audit table (PostgreSQL vs MongoDB) for products, inventory, orders, payments, users and seller/admin permissions
- Identity provider: Keycloak

## Authentication
- **Token verification:** FastAPI verifies tokens locally with PyJWT. Revoked tokens work until they expire. Alternatives: joserfc, Authlib, introspection.
- **User link:** `users.keycloak_sub` maps to our own `users.id`, so foreign keys don't depend on Keycloak.
- **Email:** stays unique. A re-created Keycloak account with the same email is rejected, not relinked.
- **API docs login:** a dev-only public client, `congo-docs`. Docs are off unless `DOCS_ENABLED=true`.
- **Realm config:** console partial export, imported at startup. Existing realms aren't updated. Revisit configuration as code when adding test and prod.
- **Environments:** dev, test and prod, each with its own Keycloak and databases, added after phase 3.

## Checkout
- **Stock:** carts don't reserve. Placing an order reserves units, canceling releases them and shipping deducts them.
- **Retries:** an idempotency key plus a request fingerprint.
- **Declined payment:** saved as `payment_failed`, nothing reserved, cart kept.
- **Payment timing:** immediate for now. **Phase 5:** pending payments with a callback through a message broker.
- **Cards:** test numbers only; store the last 4 digits.
- **Shipping and canceling:** cancel endpoint and a command-line ship script.

## Frontend (2026-12-27)
- User-facing applications live in `apps/`; backend services live in `services/`.
- `apps/web`: Next.js (App Router), TypeScript, Tailwind, ESLint, pnpm.
- Auth: `openid-client` + `iron-session`, tokens handled server-side (BFF).
