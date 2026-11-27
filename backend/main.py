"""FastAPI backend: runs the town in the background and serves the live dashboard.

Run locally:  uvicorn backend.main:create_default_app --factory --port 8000

Environment variables (all optional):
  ANTHROPIC_API_KEY  enables Claude; without it every sector uses rules
  CLAUDE_SECTORS     comma list of sectors that ask Claude, or "all" (default "power,air,emergency")
  DB_PATH            SQLite file (default smart_town.db)
  SIMULATE           "1" runs the town in the background (default), "0" disables
  TICK_SECONDS       real seconds per simulated minute (default 1)
"""
from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Iterable

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.store import Store
from town.engine import TownEngine

DASHBOARD_DIR = Path(__file__).resolve().parent.parent / "dashboard"
DEFAULT_CLAUDE_SECTORS = "power,air,emergency"


def create_app(
    store: Store,
    claude_sectors: Iterable[str] = (),
    simulate: bool = True,
    tick_seconds: float = 1.0,
    seed: int | None = None,
) -> FastAPI:
    engine = TownEngine(store, claude_sectors=claude_sectors, seed=seed)

    async def run_town() -> None:
        while True:
            await asyncio.to_thread(engine.step)
            await asyncio.sleep(tick_seconds)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        task = asyncio.create_task(run_town()) if simulate else None
        yield
        if task:
            task.cancel()

    app = FastAPI(title="Smart Town", version="0.3.0", lifespan=lifespan)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/town")
    def town() -> dict[str, Any]:
        return engine.snapshot()

    # Mounted last so API routes win over the static dashboard.
    app.mount("/", StaticFiles(directory=DASHBOARD_DIR, html=True), name="dashboard")
    return app


def create_default_app() -> FastAPI:
    """Entry point for uvicorn: reads settings from environment variables."""
    raw = os.environ.get("CLAUDE_SECTORS", DEFAULT_CLAUDE_SECTORS)
    names = [part.strip() for part in raw.split(",") if part.strip()]
    return create_app(
        store=Store(os.environ.get("DB_PATH", "smart_town.db")),
        claude_sectors=names,
        simulate=os.environ.get("SIMULATE", "1") == "1",
        tick_seconds=float(os.environ.get("TICK_SECONDS", "1")),
    )
