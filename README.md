# FastAPI Production Template

A reusable Docker-based FastAPI backend template.

## Features

- FastAPI and Uvicorn
- Python 3.13
- PostgreSQL 17
- Async SQLAlchemy 2.0
- Alembic migrations
- Redis
- Celery Worker and Celery Beat
- Flower
- Mailpit
- JWT authentication
- Refresh token rotation
- Docker Compose
- Multi-stage production builds
- Nginx reverse proxy
- Automatic Let's Encrypt certificates
- Automatic certificate renewal
- Makefile automation

## Requirements

- Git
- Docker Engine
- Docker Compose v2
- Make
- OpenSSL
- Linux server for production deployment

## Local development

Generate environment configuration:

```bash
make init
```

Start the application:

```bash
docker compose up -d --build
```

Available services:

| Service | URL |
|---|---|
| FastAPI | http://localhost:8000 |
| Swagger | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| Health check | http://localhost:8000/health |
| Flower | http://localhost:5555 |
| Mailpit | http://localhost:8025 |

## First production deployment

Configure an A record for the domain pointing to the
public IPv4 address of the server.

Ports 80 and 443 must be accessible from the Internet.

Generate environment configuration:

```bash
make prod-init
```

Edit the `.env` file and configure:

- COMPOSE_PROJECT_NAME
- DOMAIN
- CERTBOT_EMAIL
- CERTBOT_STAGING
- Application settings

Validate production configuration:

```bash
make prod-config
```

Start the application and HTTPS infrastructure:

```bash
docker compose -f prod.yml -f prod.certbot.yml up -d --build
```

Nginx will start in HTTP initialization mode if no
certificate exists. Certbot will automatically obtain
the certificate, and Nginx will switch to HTTPS.

Check infrastructure status:

```bash
make prod-ps
make certbot-logs
```

## Production updates

```bash
git pull --ff-only
docker compose -f prod.yml up -d --build
```

Do not use `--remove-orphans` when running application-only
production updates. Nginx and Certbot intentionally remain
outside the application-only Compose configuration.

Do not change COMPOSE_PROJECT_NAME after deployment.

## Certificate management

Check certificate status:

```bash
make ssl-status
```

Check renewal:

```bash
make ssl-renew
```

Test renewal:

```bash
make ssl-test
```

Certificates are normally managed automatically.

If certificate issuance fails, fix the underlying problem.
Certbot will retry automatically. To trigger an earlier
retry after the problem has been resolved:

```bash
make ssl-retry
```

## Database migrations

Generate a new migration:

```bash
make makemigrations MSG="add new table"
```

Apply migrations:

```bash
make migrate
```

Check migration status:

```bash
make migration-status
```

Production migrations are applied automatically by the
dedicated migration service.

## Administrative commands

Create a local administrator:

```bash
make createsuperuser
```

Create a production administrator:

```bash
make prod-createsuperuser
```

## Security

Never commit the real `.env` file.

Never expose PostgreSQL or Redis directly to the Internet.

Do not use `docker compose down -v` unless you explicitly
intend to delete persistent application data.

Use separate Compose project names for development,
testing and production deployments on the same host.

## Project status

Under development.

The application and deployment infrastructure are
implemented, but automated tests, CI/CD, backup and
restore tooling must be completed and verified before
using this template for real production workloads.
