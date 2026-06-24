"""
Shared test fixtures for the Grant Management Portal test suite.

Uses SQLite with aiosqlite for in-memory testing (no Docker required).
Provides pre-configured fixtures for users, roles, tokens, grants, and applications.
"""

import asyncio
import uuid
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, insert, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import selectinload

from app.core.security import create_access_token, hash_password
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.application import Application, ApplicationStatus
from app.models.grant import Grant
from app.models.role import Role
from app.models.user import User
from app.models.user_role import user_roles

# ── Test database engine (SQLite in-memory, shared cache) ────────────────
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

engine_test = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False},
)
TestSessionLocal = async_sessionmaker(
    engine_test, class_=AsyncSession, expire_on_commit=False
)


# ── Event loop fixture ───────────────────────────────────────────────────
@pytest.fixture(scope="session")
def event_loop():
    """Create a session-scoped event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


# ── Database setup / teardown ────────────────────────────────────────────
@pytest_asyncio.fixture(autouse=True)
async def setup_database():
    """Create all tables before each test and drop them after."""
    async with engine_test.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine_test.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


# ── Database session fixture ────────────────────────────────────────────
@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide a fresh database session for each test."""
    async with TestSessionLocal() as session:
        yield session


# ── Override FastAPI get_db dependency ───────────────────────────────────
async def override_get_db():
    """Dependency override for FastAPI to use the test database."""
    async with TestSessionLocal() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db


# ── HTTP client fixture ─────────────────────────────────────────────────
@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Provide an async HTTP client for testing API endpoints."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ── Seed roles fixture ──────────────────────────────────────────────────
@pytest_asyncio.fixture
async def seed_roles(db_session: AsyncSession) -> dict[str, Role]:
    """Seed ADMIN, GRANTOR, GRANTEE roles and return a name->Role mapping."""
    roles: dict[str, Role] = {}
    for name in ["ADMIN", "GRANTOR", "GRANTEE"]:
        role = Role(name=name)
        db_session.add(role)
    await db_session.commit()

    # Re-query to get committed roles
    for name in ["ADMIN", "GRANTOR", "GRANTEE"]:
        result = await db_session.execute(select(Role).where(Role.name == name))
        roles[name] = result.scalar_one()

    return roles


# ── User fixtures ────────────────────────────────────────────────────────
@pytest_asyncio.fixture
async def admin_user(db_session: AsyncSession, seed_roles: dict[str, Role]) -> User:
    """Create and return an admin user with the ADMIN role."""
    user = User(
        name="Admin",
        email="admin@test.com",
        password_hash=hash_password("Admin@123"),
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    # Assign role via association table
    await db_session.execute(
        insert(user_roles).values(user_id=user.id, role_id=seed_roles["ADMIN"].id)
    )
    await db_session.commit()

    # Re-fetch with roles loaded
    result = await db_session.execute(
        select(User).options(selectinload(User.roles)).where(User.id == user.id)
    )
    return result.scalar_one()


@pytest_asyncio.fixture
async def grantor_user(db_session: AsyncSession, seed_roles: dict[str, Role]) -> User:
    """Create and return a grantor user with the GRANTOR role."""
    user = User(
        name="Grantor",
        email="grantor@test.com",
        password_hash=hash_password("Grantor@123"),
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    await db_session.execute(
        insert(user_roles).values(user_id=user.id, role_id=seed_roles["GRANTOR"].id)
    )
    await db_session.commit()

    result = await db_session.execute(
        select(User).options(selectinload(User.roles)).where(User.id == user.id)
    )
    return result.scalar_one()


@pytest_asyncio.fixture
async def grantee_user(db_session: AsyncSession, seed_roles: dict[str, Role]) -> User:
    """Create and return a grantee user with the GRANTEE role."""
    user = User(
        name="Grantee",
        email="grantee@test.com",
        password_hash=hash_password("Grantee@123"),
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    await db_session.execute(
        insert(user_roles).values(user_id=user.id, role_id=seed_roles["GRANTEE"].id)
    )
    await db_session.commit()

    result = await db_session.execute(
        select(User).options(selectinload(User.roles)).where(User.id == user.id)
    )
    return result.scalar_one()


# ── Token fixtures ───────────────────────────────────────────────────────
@pytest_asyncio.fixture
def admin_token(admin_user: User) -> str:
    """Return a valid JWT for the admin user."""
    return create_access_token(str(admin_user.id), ["ADMIN"])


@pytest_asyncio.fixture
def grantor_token(grantor_user: User) -> str:
    """Return a valid JWT for the grantor user."""
    return create_access_token(str(grantor_user.id), ["GRANTOR"])


@pytest_asyncio.fixture
def grantee_token(grantee_user: User) -> str:
    """Return a valid JWT for the grantee user."""
    return create_access_token(str(grantee_user.id), ["GRANTEE"])


# ── Sample data fixtures ────────────────────────────────────────────────
@pytest_asyncio.fixture
async def sample_grant(db_session: AsyncSession, grantor_user: User) -> Grant:
    """Create and return a sample grant owned by the grantor user."""
    grant = Grant(
        title="Test Grant",
        description="A test grant for unit testing",
        amount=10000.00,
        grantor_id=grantor_user.id,
    )
    db_session.add(grant)
    await db_session.commit()
    await db_session.refresh(grant)
    return grant


@pytest_asyncio.fixture
async def sample_application(
    db_session: AsyncSession,
    sample_grant: Grant,
    grantee_user: User,
) -> Application:
    """Create and return a sample application for the sample grant."""
    application = Application(
        grant_id=sample_grant.id,
        grantee_id=grantee_user.id,
        proposal="My detailed test proposal for funding.",
        status=ApplicationStatus.SUBMITTED.value,
    )
    db_session.add(application)
    await db_session.commit()
    await db_session.refresh(application)
    return application
