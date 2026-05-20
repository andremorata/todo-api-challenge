import sqlite3

from fastapi import APIRouter, Depends

from app.auth import require_api_key
from app.db import get_db
from app.models.stats import Stats
from app.services.stats import StatsService

router = APIRouter(
    tags=["stats"],
    dependencies=[Depends(require_api_key)],
)


@router.get("/stats", response_model=Stats)
def get_stats(conn: sqlite3.Connection = Depends(get_db)) -> Stats:
    return StatsService(conn).compute()
