# macOS: WeasyPrint (PDF reports) needs Homebrew's pango; Python builds such as Anaconda do not look
# in Homebrew's library folder by themselves. Harmless elsewhere.
ifeq ($(shell uname -s),Darwin)
export DYLD_FALLBACK_LIBRARY_PATH ?= /opt/homebrew/lib:/usr/local/lib
endif

.PHONY: verification-pack staging staging-down admin-login prod-rehearsal prod-rehearsal-down charts reports keys places dev share ngrok api worker rules-import rules-export web-install web web-check api-types e2e db-up db-down migrate install ephe fmt lint typecheck arch test check hooks

install:          ## Create/refresh the virtual environment from uv.lock
	uv sync

ephe:             ## Download pinned Swiss Ephemeris files into .ephe/ (checksum-verified)
	uv run python scripts/fetch_ephemeris.py .ephe

fmt:              ## Auto-format and auto-fix lint issues
	uv run ruff format .
	uv run ruff check --fix .

lint:             ## Lint and check formatting (no changes)
	uv run ruff format --check .
	uv run ruff check .

typecheck:        ## Strict static type checking
	uv run mypy

arch:             ## Enforce package dependency rules (ADR-0002)
	uv run lint-imports

test:             ## Run all tests
	uv run pytest

check: lint typecheck arch test   ## Everything that must pass before a commit

hooks:            ## Install git pre-commit hooks
	uv run pre-commit install

charts: ## Draw golden charts to out/charts/ for visual comparison with JH (no network, no email)
	uv run python scripts/preview_charts.py

reports: ## Kundli PDFs for every golden chart into out/reports/ (no email is ever sent, ADR-0012)
	uv run python scripts/render_reports.py

db-up: ## Start local Postgres and the Mailpit inbox (Docker) and wait until ready
	docker compose up -d --wait db mailpit

db-down: ## Stop the local Postgres (data is kept in a Docker volume)
	docker compose down

migrate: ## Apply database migrations to DATABASE_URL (.env)
	uv run alembic -c server/alembic.ini upgrade head

keys: ## Print fresh encryption / blind-index keys in .env format (keep secret, never commit)
	@uv run python scripts/generate_keys.py

places: ## Download GeoNames cities and import them into DATABASE_URL (run make migrate first)
	uv run python scripts/load_places.py

dev: ## Start everything (database, Mailpit, API, worker, website) in one terminal; Ctrl-C stops it
	./scripts/dev.sh

share: ## Share the local site through ngrok (e.g. for the verifier); Ctrl-C stops it
	./scripts/share.sh

ngrok: share ## Same as `make share`

api: ## Run the API locally with auto-reload (http://127.0.0.1:8000/docs)
	uv run uvicorn jyotish_server.api:create_app --factory --reload --host 127.0.0.1 --port 8000

worker: ## Run the background worker (report generation); Ctrl-C finishes the current job and stops
	uv run python -m jyotish_server.worker_main

web-install: ## Install the website's dependencies (pnpm)
	cd web && pnpm install --frozen-lockfile

web: ## Run the website locally (http://localhost:3000; start the API with `make api`)
	cd web && pnpm dev

web-check: ## Website lint, types, tests and production build
	cd web && pnpm lint && pnpm typecheck && pnpm test && pnpm build

api-types: ## Regenerate web/openapi.json and the website's typed API client from the server
	cd web && pnpm api:types

e2e: ## Browser tests of the purchase flow against a full local stack (fake payments, Mailpit)
	./scripts/e2e.sh

rules-import: ## Import the repository's rules into the database as the active release (ADR-0014)
	uv run python scripts/import_rules.py


rules-export: ## Write the active Rule Studio release back to the rule and text files (then review and commit)
	uv run python scripts/export_rules.py

verification-pack: ## Ten test births with their Kundli PDFs and a checklist, for checking against JH (out/verification/)
	uv run python scripts/verification_pack.py

staging: ## Staging: the production setup on this computer, its own database; look here before going live
	./scripts/rehearse.sh

staging-down: ## Stop staging and delete its data
	./scripts/rehearse.sh down

admin-login: ## Sign in to the live admin pages without email (over SSH)
	./scripts/admin-login.sh

prod-rehearsal: ## Run the production setup (deploy/) on this computer with Mailpit and fake payments
	./scripts/rehearse.sh

prod-rehearsal-down: ## Stop the production rehearsal and delete its data
	./scripts/rehearse.sh down
