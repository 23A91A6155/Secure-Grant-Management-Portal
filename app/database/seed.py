"""
Database seeding module.

Seeds the database with initial roles (ADMIN, GRANTOR, GRANTEE) and a
default admin user. This script is designed to be idempotent — running
it multiple times will not create duplicates.
"""

import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import async_session_factory
from app.models.role import Role
from app.models.user import User
from app.models.user_role import user_roles
from app.core.security import hash_password

logger = logging.getLogger(__name__)

# Default roles to seed
DEFAULT_ROLES = ["ADMIN", "GRANTOR", "GRANTEE"]

# Default admin user credentials
DEFAULT_ADMIN_EMAIL = "admin@example.com"
DEFAULT_ADMIN_PASSWORD = "Admin@123"
DEFAULT_ADMIN_NAME = "Admin"


async def seed_roles(db: AsyncSession) -> dict[str, Role]:
    """
    Seed default roles into the database.

    Returns:
        A dictionary mapping role names to Role objects.
    """
    role_map: dict[str, Role] = {}

    for role_name in DEFAULT_ROLES:
        result = await db.execute(select(Role).where(Role.name == role_name))
        existing_role = result.scalar_one_or_none()

        if existing_role is None:
            role = Role(name=role_name)
            db.add(role)
            await db.flush()
            role_map[role_name] = role
            logger.info("Created role: %s", role_name)
        else:
            role_map[role_name] = existing_role
            logger.info("Role already exists: %s", role_name)

    return role_map


async def seed_admin_user(db: AsyncSession, role_map: dict[str, Role]) -> None:
    """
    Seed the default admin user.

    Creates an admin user with predefined credentials if one doesn't already exist.
    Assigns the ADMIN role to the user.
    """
    result = await db.execute(select(User).where(User.email == DEFAULT_ADMIN_EMAIL))
    existing_user = result.scalar_one_or_none()

    if existing_user is None:
        admin_user = User(
            name=DEFAULT_ADMIN_NAME,
            email=DEFAULT_ADMIN_EMAIL,
            password_hash=hash_password(DEFAULT_ADMIN_PASSWORD),
        )
        db.add(admin_user)
        await db.flush()

        # Assign ADMIN role via explicit insert (avoids greenlet lazy-load issue)
        admin_role = role_map.get("ADMIN")
        if admin_role:
            from sqlalchemy import insert
            await db.execute(
                insert(user_roles).values(
                    user_id=admin_user.id, role_id=admin_role.id
                )
            )
            await db.flush()

        logger.info("Created default admin user: %s", DEFAULT_ADMIN_EMAIL)
    else:
        logger.info("Admin user already exists: %s", DEFAULT_ADMIN_EMAIL)


async def run_seed() -> None:
    """
    Run the complete database seeding process.

    Seeds roles and the default admin user in a single transaction.
    """
    logger.info("Starting database seeding...")

    async with async_session_factory() as db:
        try:
            role_map = await seed_roles(db)
            await seed_admin_user(db, role_map)
            await db.commit()
            logger.info("Database seeding completed successfully.")
        except Exception as e:
            await db.rollback()
            logger.error("Database seeding failed: %s", str(e))
            raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_seed())
