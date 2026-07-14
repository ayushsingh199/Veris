.PHONY: help install lint format typecheck test check clean docker-build docker-up docker-down serve worker cli-version cli-doctor demo-seed demo frontend-install frontend-dev

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "%-16s %s\n", $$1, $$2}'

install: ## Install dependencies (including dev) via uv
	uv sync

lint: ## Run ruff and black in check mode
	uv run ruff check .
	uv run black --check .

format: ## Auto-format code with ruff and black
	uv run ruff check --fix .
	uv run black .

typecheck: ## Run mypy static type checking
	uv run mypy

test: ## Run the test suite with coverage
	uv run pytest

check: lint typecheck test ## Run lint, typecheck, and test

clean: ## Remove caches and build artifacts
	rm -rf .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov dist build
	find . -type d -name '__pycache__' -not -path './.venv/*' -exec rm -rf {} +

docker-build: ## Build the Docker image
	docker compose build

docker-up: ## Start the app container
	docker compose up

docker-down: ## Stop and remove containers
	docker compose down

serve: ## Run the Veris API locally with uvicorn
	uv run veris serve

worker: ## Run a background job worker locally
	uv run veris worker

cli-version: ## Print release/build metadata
	uv run veris version

cli-doctor: ## Run runtime diagnostics
	uv run veris doctor

demo-seed: ## Generate demo/veris.db + demo/reports (mock provider, no API key)
	uv run python scripts/seed_demo_data.py

demo: ## Seed demo data (if missing) and serve the API against it
	@test -f demo/veris.db || $(MAKE) demo-seed
	VERIS_STORAGE_DATABASE_URL=sqlite:///demo/veris.db VERIS_API_REPORTS_OUTPUT_DIR=demo/reports uv run veris serve

frontend-install: ## Install frontend dependencies
	cd frontend && npm install

frontend-dev: ## Run Veris Studio in demo mode against the local API
	cd frontend && NEXT_PUBLIC_DEMO_MODE=true npm run dev
