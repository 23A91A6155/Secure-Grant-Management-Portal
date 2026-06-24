import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.grant import Grant


class GrantRepository:
    """Repository for Grant entity database operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, grant: Grant) -> Grant:
        self.db.add(grant)
        await self.db.commit()
        await self.db.refresh(grant)
        return grant

    async def get_by_id(self, grant_id: uuid.UUID) -> Grant | None:
        query = select(Grant).options(selectinload(Grant.applications)).where(Grant.id == grant_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_all(self) -> list[Grant]:
        query = select(Grant).order_by(Grant.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def update(self, grant: Grant, data: dict) -> Grant:
        for key, value in data.items():
            if value is not None:
                setattr(grant, key, value)
        await self.db.commit()
        await self.db.refresh(grant)
        return grant

    async def delete(self, grant: Grant) -> None:
        await self.db.delete(grant)
        await self.db.commit()
