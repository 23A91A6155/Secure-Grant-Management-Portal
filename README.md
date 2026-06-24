# Grant Management Portal

A secure, production-ready **Grant Management Portal** built with **FastAPI**, **PostgreSQL**, **Redis**, and **Docker**. Features Role-Based Access Control (RBAC), JWT authentication, Google OAuth2 login, and comprehensive API documentation.

---

## Architecture

```
┌─────────────┐     ┌──────────────────────────────────────────────────────────┐
│   Client     │     │                    FastAPI Application                   │
│  (Browser/   │────▶│                                                          │
│   Postman)   │     │  ┌──────────┐   ┌───────────┐   ┌──────────────────┐   │
│              │◀────│  │  Routes   │──▶│  Services  │──▶│  Repositories    │   │
│              │     │  │(Controllers)  │ (Business  │   │  (Data Access)   │   │
│              │     │  │          │   │  Logic)    │   │                  │   │
│              │     │  └──────────┘   └───────────┘   └────────┬─────────┘   │
│              │     │       │                                   │             │
│              │     │  ┌──────────┐                    ┌───────▼──────────┐   │
│              │     │  │Middleware│                    │   PostgreSQL     │   │
│              │     │  │(Auth/RBAC)                    │   Database       │   │
│              │     │  └──────────┘                    └──────────────────┘   │
│              │     │                                  ┌──────────────────┐   │
│              │     │                                  │   Redis Cache    │   │
│              │     │                                  └──────────────────┘   │
│              │     └──────────────────────────────────────────────────────────┘
└─────────────┘
```

### Design Patterns
- **MVC Architecture** — Routes (Controllers), Services, Models
- **Repository-Service Pattern** — Clean separation of data access from business logic
- **Dependency Injection** — FastAPI's built-in DI for database sessions and auth

---

## Tech Stack

| Component       | Technology           |
|-----------------|----------------------|
| Language        | Python 3.12          |
| Framework       | FastAPI              |
| Database        | PostgreSQL 16        |
| Cache           | Redis 7              |
| ORM             | SQLAlchemy 2.0 (async) |
| Migrations      | Alembic              |
| Validation      | Pydantic v2          |
| Authentication  | JWT + Google OAuth2  |
| Testing         | pytest + pytest-cov  |
| Containerization| Docker & Docker Compose |

---

## Quick Start

### Prerequisites
- **Docker & Docker Compose** (recommended)
- **Python 3.12+** (for local development)

### Running with Docker (Recommended)

```bash
# 1. Clone the repository
git clone <repo-url>
cd "Secure Grant Management Portal"

# 2. Copy environment variables
cp .env.example .env

# 3. Start all services
docker-compose up --build
```

The API will be available at:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **API Base URL**: http://localhost:8000

### Running Locally

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up PostgreSQL and Redis (ensure they are running)
# 4. Update .env with your database credentials

# 5. Run database migrations
alembic upgrade head

# 6. Start the application
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## Environment Variables

| Variable              | Description                          | Default                                    |
|-----------------------|--------------------------------------|--------------------------------------------|
| `DATABASE_URL`        | PostgreSQL connection string         | `postgresql+asyncpg://postgres:postgres@db:5432/grantdb` |
| `JWT_SECRET`          | Secret key for JWT signing           | (change in production!)                    |
| `JWT_EXPIRE_MINUTES`  | JWT token expiration in minutes      | `60`                                       |
| `GOOGLE_CLIENT_ID`    | Google OAuth2 client ID              | —                                          |
| `GOOGLE_CLIENT_SECRET`| Google OAuth2 client secret          | —                                          |
| `GOOGLE_REDIRECT_URI` | Google OAuth2 redirect URI           | `http://localhost:8000/api/auth/google/callback` |
| `POSTGRES_DB`         | PostgreSQL database name             | `grantdb`                                  |
| `POSTGRES_USER`       | PostgreSQL username                  | `postgres`                                 |
| `POSTGRES_PASSWORD`   | PostgreSQL password                  | `postgres`                                 |
| `REDIS_URL`           | Redis connection string              | `redis://cache:6379/0`                     |
| `ENVIRONMENT`         | Application environment              | `development`                              |

---

## Database

### Migrations

```bash
# Apply all migrations
alembic upgrade head

# Create a new migration
alembic revision --autogenerate -m "description"

# Rollback one migration
alembic downgrade -1

# View migration history
alembic history
```

### Seeding

The database is **automatically seeded** on application startup with:

| Data              | Details                    |
|-------------------|----------------------------|
| **Roles**         | ADMIN, GRANTOR, GRANTEE    |
| **Admin User**    | admin@example.com          |
| **Admin Password**| Admin@123                  |

> ⚠️ Change the default admin password in production!

---

## Authentication

### JWT Authentication

All protected endpoints require the `Authorization: Bearer <token>` header.

JWT Payload structure:
```json
{
  "userId": "uuid",
  "roles": ["GRANTEE"],
  "iat": "...",
  "exp": "..."
}
```

Tokens expire after **60 minutes** (configurable via `JWT_EXPIRE_MINUTES`).

### Google OAuth2 Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Navigate to **APIs & Services** → **Credentials**
4. Create **OAuth 2.0 Client ID** (Web Application)
5. Add `http://localhost:8000/api/auth/google/callback` as Authorized redirect URI
6. Copy the Client ID and Client Secret to your `.env` file

**Flow:**
1. `GET /api/auth/google` → Redirects to Google consent screen
2. Google redirects back to `/api/auth/google/callback` with authorization code
3. Backend exchanges code for access token, fetches user profile
4. Creates user if new (assigns GRANTEE role), generates JWT

---

## API Endpoints

### Authentication

| Method | Endpoint                     | Description               | Auth Required |
|--------|------------------------------|---------------------------|---------------|
| POST   | `/api/auth/register`         | Register new user         | No            |
| POST   | `/api/auth/login`            | Login with credentials    | No            |
| GET    | `/api/auth/google`           | Initiate Google OAuth     | No            |
| GET    | `/api/auth/google/callback`  | Google OAuth callback     | No            |

### Users (ADMIN only)

| Method | Endpoint                     | Description               | Roles        |
|--------|------------------------------|---------------------------|--------------|
| GET    | `/api/users`                 | List all users            | ADMIN        |
| POST   | `/api/users/{userId}/roles`  | Assign role to user       | ADMIN        |

### Grants

| Method | Endpoint                     | Description               | Roles                    |
|--------|------------------------------|---------------------------|--------------------------|
| POST   | `/api/grants`                | Create new grant          | GRANTOR                  |
| GET    | `/api/grants`                | List all grants           | ADMIN, GRANTOR, GRANTEE  |
| GET    | `/api/grants/{grantId}`      | Get grant details         | ADMIN, GRANTOR, GRANTEE  |
| PUT    | `/api/grants/{grantId}`      | Update grant (owner only) | GRANTOR                  |
| DELETE | `/api/grants/{grantId}`      | Delete grant              | ADMIN, Owner GRANTOR     |

### Applications

| Method | Endpoint                              | Description                  | Roles              |
|--------|---------------------------------------|------------------------------|---------------------|
| POST   | `/api/grants/{grantId}/apply`         | Apply for a grant            | GRANTEE             |
| GET    | `/api/grants/{grantId}/applications`  | List grant applications      | Owner GRANTOR       |
| GET    | `/api/applications/{appId}`           | Get application details      | Owner, Grant Owner, ADMIN |

---

## Roles & Permissions

| Role     | Capabilities                                              |
|----------|-----------------------------------------------------------|
| ADMIN    | Assign roles, view users, delete any grant, view all      |
| GRANTOR  | Create/update/delete own grants, view applications        |
| GRANTEE  | View grants, apply for grants, view own applications      |

---

## Testing

```bash
# Run all tests with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest app/tests/test_auth.py -v

# Run with detailed output
pytest -v --tb=short

# Generate HTML coverage report
pytest --cov=app --cov-report=html
# Open coverage/index.html in browser
```

### Test Categories
- **Unit Tests**: JWT, password hashing, RBAC logic
- **Integration Tests**: Registration, login, grant CRUD, applications
- **Security Tests**: Missing tokens (401), invalid tokens (401), wrong roles (403)

---

## Project Structure

```
Secure Grant Management Portal/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application factory
│   ├── api/                    # API route handlers
│   │   ├── auth.py             # Authentication endpoints
│   │   ├── users.py            # User management endpoints
│   │   ├── grants.py           # Grant CRUD endpoints
│   │   └── applications.py     # Application endpoints
│   ├── core/                   # Core configuration & security
│   │   ├── config.py           # Application settings (pydantic-settings)
│   │   ├── security.py         # JWT & password utilities
│   │   ├── oauth.py            # Google OAuth2 integration
│   │   ├── exceptions.py       # Custom exception classes
│   │   └── dependencies.py     # FastAPI dependencies (auth, RBAC)
│   ├── database/               # Database configuration
│   │   ├── base.py             # SQLAlchemy declarative base
│   │   ├── session.py          # Async engine & session factory
│   │   └── seed.py             # Database seeding script
│   ├── models/                 # SQLAlchemy ORM models
│   │   ├── user.py
│   │   ├── role.py
│   │   ├── grant.py
│   │   ├── application.py
│   │   └── user_role.py
│   ├── schemas/                # Pydantic v2 request/response schemas
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── grant.py
│   │   ├── application.py
│   │   └── common.py
│   ├── repositories/           # Data access layer
│   │   ├── user_repository.py
│   │   ├── role_repository.py
│   │   ├── grant_repository.py
│   │   └── application_repository.py
│   ├── services/               # Business logic layer
│   │   ├── auth_service.py
│   │   ├── user_service.py
│   │   ├── grant_service.py
│   │   └── application_service.py
│   ├── middleware/             # Middleware & exception handlers
│   │   └── error_handler.py
│   ├── utils/                 # Utility modules
│   │   └── cache.py           # Redis cache utilities
│   └── tests/                 # Test suite
│       ├── conftest.py        # Shared fixtures
│       ├── test_auth.py
│       ├── test_jwt.py
│       ├── test_rbac.py
│       ├── test_grants.py
│       ├── test_applications.py
│       └── test_users.py
├── alembic/                   # Alembic migrations
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 001_initial_create_all_tables.py
├── .env                       # Environment variables (do not commit)
├── .env.example               # Environment template
├── .gitignore
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml             # Pytest & coverage configuration
├── requirements.txt
├── PROJECT_PLAN.md
├── README.md
└── postman_collection.json
```

---

## Deployment

### Production Checklist

1. **Change all default secrets** (`JWT_SECRET`, `POSTGRES_PASSWORD`, admin password)
2. **Set `ENVIRONMENT=production`** in `.env`
3. **Configure Google OAuth2** with production redirect URIs
4. **Enable HTTPS** via reverse proxy (nginx/Traefik)
5. **Set up database backups** for PostgreSQL
6. **Configure CORS** origins to match your frontend domain
7. **Use Docker secrets** or a vault for sensitive configuration

### Production Docker Compose

```bash
docker-compose -f docker-compose.yml up -d --build
```

### Health Check

```bash
curl http://localhost:8000/health
# {"status": "healthy", "service": "Grant Management Portal"}
```

---

## Postman Collection

Import `postman_collection.json` into Postman for a ready-to-use collection of all API endpoints with example requests. Set the `base_url` variable to `http://localhost:8000` and `token` to your JWT after login.

---

## License

This project is proprietary. All rights reserved.
