# FastAPI Production Template

Reusable production-ready FastAPI backend template.

## Technology stack

- Python 3.13
- FastAPI
- SQLAlchemy
- PostgreSQL
- Alembic
- Redis
- Celery
- Docker
- Docker Compose
- Nginx
- Certbot
- GitHub Actions

## Local development

Prepare the environment configuration:

```bash
cp .env.example .env
```

Start the application:

```bash
docker compose up -d --build
```

## First production deployment

Configure the domain, administrator email and production secrets
in the environment configuration.

```bash
docker compose -f prod.yml -f prod.certbot.yml up -d --build
```

## Production updates

```bash
git pull --ff-only
docker compose -f prod.yml up -d --build
```

## Important

Do not use `--remove-orphans` during ordinary production updates.

Do not remove persistent Docker volumes unless you explicitly
intend to delete application data.

## Project status

Under development.
