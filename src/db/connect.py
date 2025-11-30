from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from typing import AsyncGenerator, Annotated
from sqlmodel import SQLModel
from fastapi import Depends

from src.config import settings

async_engine = create_async_engine(
    url=settings.DATABASE_URL,
    echo=True
)

async def create_connection() -> None:
    async with async_engine.begin() as conn:
        from src.db.models import account_models  # Import models here to register them
        await conn.run_sync(SQLModel.metadata.create_all)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async_session = async_sessionmaker(
        bind=async_engine, class_=AsyncSession, expire_on_commit=False
    )

    async with async_session() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]