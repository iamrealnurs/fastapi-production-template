.DEFAULT_GOAL := help

SHELL := /bin/bash

DEV := docker compose
PROD := docker compose -f prod.yml
FULL_PROD := docker compose -f prod.yml -f prod.certbot.yml

.PHONY: help init up down build restart logs ps shell
.PHONY: db-shell redis-shell health format lint typecheck
.PHONY: test coverage security check clean

help: ## Show available commands
	@awk 'BEGIN {FS = ":.*##"; printf "\nAvailable commands:\n\n"} /^[a-zA-Z_-]+:.*##/ {printf "  %-20s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

init: ## Generate local environment configuration
	./scripts/bootstrap.sh

up: ## Start development environment
	$(DEV) up -d --build

down: ## Stop development environment without deleting volumes
	$(DEV) down

build: ## Build development images
	$(DEV) build

restart: ## Restart development services
	$(DEV) restart

logs: ## Follow development logs
	$(DEV) logs -f --tail=100

ps: ## Show development containers
	$(DEV) ps

shell: ## Open application shell
	$(DEV) exec web sh

db-shell: ## Open PostgreSQL shell
	$(DEV) exec db sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

redis-shell: ## Open authenticated Redis shell
	$(DEV) exec redis sh -c 'REDISCLI_AUTH="$$REDIS_PASSWORD" redis-cli'

health: ## Check application readiness
	curl --fail --silent --show-error http://localhost:$${WEB_PUBLISHED_PORT:-8000}/health/ready
	@echo

format: ## Format Python code
	$(DEV) exec web ruff check --fix app tests
	$(DEV) exec web black app tests

lint: ## Check Python formatting and linting
	$(DEV) exec web black --check app tests
	$(DEV) exec web ruff check app tests

typecheck: ## Run static type checking
	$(DEV) exec web mypy app

test: ## Run pytest
	$(DEV) exec web pytest

coverage: ## Run tests with minimum coverage threshold
	$(DEV) exec web pytest --cov=app --cov-branch --cov-report=term-missing --cov-fail-under=90

security: ## Run security checks
	$(DEV) exec web bandit -r app
	$(DEV) exec web pip-audit

check: lint typecheck coverage security ## Run all quality checks

clean: ## Remove local Python caches
	find app tests -type d -name '__pycache__' -prune -exec rm -rf {} +
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov
	rm -f .coverage coverage.xml
