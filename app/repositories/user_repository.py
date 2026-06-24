import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.user import User
from app.models.role import Role


class UserRepository:
    """Repository for User entity database operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, user: User) -> User:
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        query = select(User).options(selectinload(User.roles)).where(User.id == user_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        query = select(User).options(selectinload(User.roles)).where(User.email == email)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_by_oauth(self, provider: str, oauth_id: str) -> User | None:
        query = select(User).options(selectinload(User.roles)).where(
            User.oauth_provider == provider, User.oauth_id == oauth_id
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_all(self) -> list[User]:
        query = select(User).options(selectinload(User.roles))
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def add_role(self, user: User, role: Role) -> User:
        if role not in user.roles:
            user.roles.append(role)
            await self.db.commit()
            await self.db.refresh(user)
        return user
