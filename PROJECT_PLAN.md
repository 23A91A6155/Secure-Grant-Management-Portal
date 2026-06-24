# Grant Management Portal — Project Plan

## Project Overview

Build a secure, multi-user Grant Management Portal with Role-Based Access Control (RBAC), JWT Authentication, Google OAuth2 Login, PostgreSQL database, Redis cache, and Dockerized deployment.

---

## User Stories

### User Story 1: User Registration & Authentication

**Title:** As a **new user**, I want to **register an account and log in** so that I can **access the grant management portal securely**.

**Acceptance Criteria:**
- User can register with name, email, and password via `POST /api/auth/register`
- Password is validated for minimum 8 characters, at least one uppercase letter, one lowercase letter, and one digit
- Duplicate email addresses are rejected with 409 Conflict
- User receives a JWT access token upon successful login via `POST /api/auth/login`
- Password is hashed with bcrypt and never returned in API responses
- JWT contains userId, roles, iat, and exp claims with 1-hour expiration

---

### User Story 2: Google OAuth2 Authentication

**Title:** As a **user**, I want to **log in using my Google account** so that I can **access the portal without creating a separate password**.

**Acceptance Criteria:**
- User can initiate Google OAuth login via `GET /api/auth/google`
- After Google consent, user is redirected to callback endpoint
- If user doesn't exist, a new account is created with the GRANTEE role
- If user already exists, their OAuth info is updated and they receive a JWT
- JWT is returned with the same structure as email/password login

---

### User Story 3: Grant Management (GRANTOR)

**Title:** As a **GRANTOR**, I want to **create, update, and delete grants** so that I can **offer funding opportunities to grantees**.

**Acceptance Criteria:**
- GRANTOR can create a grant with title, description, and amount via `POST /api/grants`
- The logged-in user is automatically associated as the grant owner
- Only the grant owner can update their own grants via `PUT /api/grants/{grantId}`
- Non-owners receive 403 Forbidden when trying to update
- Grant owner can delete their grants; ADMINs can delete any grant
- Grant amount must be greater than 0
- All authenticated users (ADMIN, GRANTOR, GRANTEE) can view grants

---

### User Story 4: Grant Application (GRANTEE)

**Title:** As a **GRANTEE**, I want to **apply for grants with a proposal** so that I can **receive funding for my projects**.

**Acceptance Criteria:**
- GRANTEE can submit a proposal for a grant via `POST /api/grants/{grantId}/apply`
- Application is created with status SUBMITTED
- Duplicate applications (same user, same grant) are rejected with 409 Conflict
- GRANTEE can view their own applications
- Proposal field is required and cannot be empty

---

### User Story 5: Admin Role Management

**Title:** As an **ADMIN**, I want to **assign roles to users** so that I can **control who can create grants and apply for funding**.

**Acceptance Criteria:**
- ADMIN can assign ADMIN, GRANTOR, or GRANTEE roles to any user via `POST /api/users/{userId}/roles`
- Non-ADMIN users receive 403 Forbidden when attempting role assignment
- ADMIN can view all registered users via `GET /api/users`
- Invalid role names are rejected with 422 validation error
- Role assignment to non-existent users returns 404

---

### User Story 6: Security & Access Control

**Title:** As a **system administrator**, I want **RBAC enforcement on all endpoints** so that **unauthorized access is prevented and resources are protected**.

**Acceptance Criteria:**
- Requests without a JWT token receive 401 Unauthorized
- Requests with an invalid or expired JWT receive 401 Unauthorized
- Requests with a valid JWT but insufficient role receive 403 Forbidden
- All error responses follow the standard format: `{"success": false, "message": "...", "errors": []}`
- GRANTOR can only view applications for their own grants
- Application details are accessible only by the applicant, grant owner, or ADMIN

---

## Technical Architecture

### Layers
1. **API Layer** (Routes/Controllers) — Request handling, input validation
2. **Service Layer** — Business logic, authorization checks
3. **Repository Layer** — Data access, database queries
4. **Database Layer** — PostgreSQL with async SQLAlchemy

### Key Design Decisions
- Async throughout (asyncpg, aiosqlite for testing)
- Repository-Service pattern for clean separation of concerns
- FastAPI dependency injection for database sessions and authentication
- Pydantic v2 for request/response validation
- Alembic for database migrations with async support
- SQLite in-memory for unit tests (no Docker dependency)

---

## Milestones

| Milestone | Description                          | Status |
|-----------|--------------------------------------|--------|
| M1        | Core infrastructure & config         | ✅ Done |
| M2        | Database models & migrations         | ✅ Done |
| M3        | Schemas & validation                 | ✅ Done |
| M4        | Repositories & services              | ✅ Done |
| M5        | API routes & middleware              | ✅ Done |
| M6        | Authentication (JWT + OAuth)         | ✅ Done |
| M7        | RBAC enforcement                     | ✅ Done |
| M8        | Test suite                           | ✅ Done |
| M9        | Docker configuration                 | ✅ Done |
| M10       | Documentation & Postman              | ✅ Done |
