from fastapi import FastAPI 
from src.book.routers import book_router
from src.auth.routers import auth_router
from contextlib import asynccontextmanager
from src.db.connect import create_connection


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_connection()

    yield

version = "v1"

app = FastAPI(
    title="Book API",
    description="An API to manage books",
    version=version,
    lifespan=lifespan,
    # docs_url=None,
    # redoc_url=None
)

app.include_router(book_router, prefix=f"/app/{version}/books", tags=["books"])
app.include_router(auth_router, prefix=f"/app/{version}/auth", tags=["auth"])