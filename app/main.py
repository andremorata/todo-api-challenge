from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from app.config import get_settings
from app.db import connect, init_schema
from app.routes import attachments, stats, tags, tasks


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    Path(settings.db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = connect(settings.db_path)
    try:
        init_schema(conn)
    finally:
        conn.close()
    yield


app = FastAPI(
    title="Task Manager API",
    description="A small task manager built with FastAPI and SQLite.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["meta"], summary="Health check")
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(tasks.router)
app.include_router(tags.router)
app.include_router(attachments.router)
app.include_router(stats.router)
