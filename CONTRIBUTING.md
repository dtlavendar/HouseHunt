# Contributing to HouseHunt

Thanks for your interest. HouseHunt is a public-good project, so the bar is
that contributions make the product better for renters and buyers — not for
landlords or advertisers.

## Local setup

See [README.md](README.md) for prerequisites and setup steps.

## Development workflow

1. Branch from `main` with a descriptive name (`feature/...`, `fix/...`).
2. Run formatters and tests before pushing:
   ```bash
   # Frontend
   cd apps/web && pnpm typecheck && pnpm test

   # API
   cd apps/api && ruff check . && pytest

   # Pipeline
   cd pipeline && ruff check . && pytest
   ```
3. Open a PR with a clear description of *what* and *why*.

## Commit conventions

Conventional-ish: `feat: …`, `fix: …`, `docs: …`, `refactor: …`, `chore: …`.
Keep the subject line under 70 characters; put detail in the body.

## Database changes

All schema changes go through Alembic migrations:

```bash
cd apps/api
alembic revision -m "describe change"
# edit the generated file in infra/migrations/versions/
alembic upgrade head
```

Migrations run automatically as part of the Railway deploy.

## Deploying

- **Frontend** auto-deploys on push to `main` via Vercel.
- **API + DB** auto-deploys via Railway.
- **Pipeline** runs on the schedule defined in
  `.github/workflows/pipeline.yml`. Manual runs use `workflow_dispatch`.

## Code style

- Frontend: ESLint + Prettier. No tabs.
- Python: `ruff` + `black`. Line length 100.

## Scope

We are focused on Phase 1 of `tasks.md` for the MVP. Phase 2/3 features are
welcome but please open an issue first to confirm fit.
