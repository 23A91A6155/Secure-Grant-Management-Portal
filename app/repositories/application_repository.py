import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.application import Application


class ApplicationRepository:
    """Repository for Application entity database operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, application: Application) -> Application:
        self.db.add(application)
        await self.db.commit()
        await self.db.refresh(application)
        return application

    async def get_by_id(self, app_id: uuid.UUID) -> Application | None:
        query = select(Application).options(
            selectinload(Application.grant),
            selectinload(Application.grantee)
        ).where(Application.id == app_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_by_grant_id(self, grant_id: uuid.UUID) -> list[Application]:
        query = select(Application).where(Application.grant_id == grant_id).order_by(Application.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_by_grantee_id(self, grantee_id: uuid.UUID) -> list[Application]:
        query = select(Application).where(Application.grantee_id == grantee_id).order_by(Application.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_by_grant_and_grantee(self, grant_id: uuid.UUID, grantee_id: uuid.UUID) -> Application | None:
        query = select(Application).where(
            Application.grant_id == grant_id,
            Application.grantee_id == grantee_id
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
