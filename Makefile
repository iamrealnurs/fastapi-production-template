.DEFAULT_GOAL := help

SHELL := /bin/bash

DEV := docker compose
PROD := docker compose -f prod.yml
FULL_PROD := docker compose -f prod.yml -f prod.certbot.yml

.PHONY: help init up down build restart logs ps shell
.PHONY: db-shell redis-shell health
.PHONY: migrate makemigrations migration-status migration-check
.PHONY: createsuperuser
.PHONY: celery-logs celery-ping celery-beat-logs
.PHONY: prod-init prod-config prod-build prod-up prod-update
.PHONY: prod-down prod-restart prod-logs prod-ps
.PHONY: prod-health prod-shell prod-db-shell
.PHONY: prod-migrate prod-createsuperuser
.PHONY: ssl-status ssl-renew ssl-test ssl-retry
.PHONY: nginx-logs nginx-test nginx-reload certbot-logs
.PHONY: format black lint typecheck
.PHONY: test coverage security check clean


# ==================================================
# Help
# ==================================================

help: ## Show all available commands
	@awk 'BEGIN {FS = ":.*##"; printf "\nFastAPI Production Template\n\nAvailable commands:\n\n"} /^[a-zA-Z_-]+:.*##/ {printf "  %-24s %s\n", $$1, $$2}' $(MAKEFILE_LIST)


# ==================================================
# Local development
# ==================================================

init: ## Generate local environment configuration
	./scripts/bootstrap.sh

up: ## Start development environment
	$(DEV) up -d --build

down: ## Stop development environment without deleting volumes
	$(DEV) down

build: ## Build development images
	$(DEV) build

restart: ## Restart development services
	$(DEV) restart web celery celery-beat

logs: ## Follow development logs
	$(DEV) logs -f --tail=100

ps: ## Show development containers
	$(DEV) ps -a

shell: ## Open application shell
	$(DEV) exec web sh

db-shell: ## Open PostgreSQL shell
	$(DEV) exec db sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

redis-shell: ## Open authenticated Redis shell
	$(DEV) exec redis sh -c 'REDISCLI_AUTH="$$REDIS_PASSWORD" redis-cli'

health: ## Check application readiness
	$(DEV) exec -T web curl --fail --silent --show-error http://localhost:8000/health/ready
	@echo


# ==================================================
# Alembic
# ==================================================

migrate: ## Apply database migrations
	$(DEV) run --rm migrate

makemigrations: ## Generate migration with MSG="migration message"
	@test -n "$(MSG)" || { echo 'Usage: make makemigrations MSG="description"'; exit 1; }
	$(DEV) exec -u "$$(id -u):$$(id -g)" web alembic revision --autogenerate -m "$(MSG)"

migration-status: ## Show current database migration
	$(DEV) exec web alembic current

migration-check: ## Check models against database schema
	$(DEV) exec web alembic check


# ==================================================
# Users
# ==================================================

createsuperuser: ## Create development administrator
	$(DEV) exec web python -m app.cli createsuperuser


# ==================================================
# Celery
# ==================================================

celery-logs: ## Follow Celery Worker logs
	$(DEV) logs -f --tail=100 celery

celery-ping: ## Check Celery Worker availability
	$(DEV) exec celery celery -A app.tasks.celery_app:celery_app inspect ping --timeout=10

celery-beat-logs: ## Follow Celery Beat logs
	$(DEV) logs -f --tail=100 celery-beat


# ==================================================
# Production
# ==================================================

prod-init: ## Generate environment without overwriting existing secrets
	./scripts/bootstrap.sh
	@echo "Configure DOMAIN, CERTBOT_EMAIL and production settings in .env."

prod-config: ## Validate production Compose configurations
	$(PROD) config --quiet
	$(FULL_PROD) config --quiet
	@echo "Production configuration is valid."

prod-build: ## Build all production images
	$(FULL_PROD) build

prod-up: prod-config ## First deployment with Nginx and SSL
	$(FULL_PROD) up -d --build

prod-update: ## Pull latest Git changes and update application only
	git pull --ff-only
	$(PROD) config --quiet
	$(PROD) up -d --build

prod-down: ## Stop production services without removing containers or volumes
	$(FULL_PROD) stop

prod-restart: ## Restart production application services
	$(PROD) restart web celery celery-beat

prod-logs: ## Follow all production logs
	$(FULL_PROD) logs -f --tail=100

prod-ps: ## Show all production containers
	$(FULL_PROD) ps -a

prod-health: ## Check production application readiness
	$(PROD) exec -T web curl --fail --silent --show-error http://localhost:8000/health/ready
	@echo

prod-shell: ## Open production application shell
	$(PROD) exec web sh

prod-db-shell: ## Open production PostgreSQL shell
	$(PROD) exec db sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

prod-migrate: ## Apply pending production migrations manually
	$(PROD) run --rm migrate

prod-createsuperuser: ## Create production administrator
	$(PROD) exec web python -m app.cli createsuperuser


# ==================================================
# SSL
# ==================================================

ssl-status: ## Show SSL certificates and expiry dates
	$(FULL_PROD) exec -T certbot certbot certificates

ssl-renew: ## Check whether the SSL certificate needs renewal
	$(FULL_PROD) exec -T certbot sh -c 'certbot renew --cert-name "$$DOMAIN" --non-interactive'

ssl-test: ## Perform a test certificate renewal
	$(FULL_PROD) exec -T certbot sh -c 'certbot renew --cert-name "$$DOMAIN" --dry-run --non-interactive'

ssl-retry: ## Restart Certbot after fixing an issuance problem
	$(FULL_PROD) restart certbot


# ==================================================
# Nginx
# ==================================================

nginx-logs: ## Follow Nginx logs
	$(FULL_PROD) logs -f --tail=100 nginx

nginx-test: ## Test Nginx configuration
	$(FULL_PROD) exec -T nginx nginx -t

nginx-reload: ## Validate and gracefully reload Nginx
	$(FULL_PROD) exec -T nginx sh -c 'nginx -t && nginx -s reload'

certbot-logs: ## Follow Certbot logs
	$(FULL_PROD) logs -f --tail=100 certbot


# ==================================================
# Code quality
# ==================================================

format: ## Fix linting and format Python code
	$(DEV) exec web ruff check --fix app tests migrations
	$(DEV) exec web black app tests migrations

black: ## Format Python code with Black
	$(DEV) exec web black app tests migrations

lint: ## Check formatting and linting
	$(DEV) exec web black --check app tests migrations
	$(DEV) exec web ruff check app tests migrations

typecheck: ## Run static type checking
	$(DEV) exec web mypy app

test: ## Run Pytest
	$(DEV) exec web pytest

coverage: ## Run tests with minimum coverage threshold
	$(DEV) exec web pytest --cov=app --cov-branch --cov-report=term-missing --cov-fail-under=90

security: ## Run security checks
	$(DEV) exec web bandit -r app
	$(DEV) exec web pip-audit

check: lint typecheck coverage security ## Run all quality checks

clean: ## Remove local Python caches only
	find app tests migrations -type d -name '__pycache__' -prune -exec rm -rf {} +
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov
	rm -f .coverage coverage.xml
