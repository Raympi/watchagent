import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import router
from app.config import settings
from app.database import Base, engine
from app.poller import poll_forever

logging.basicConfig(level=logging.INFO)

os.makedirs("data", exist_ok=True)

Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    poller_task = None

    if settings.enable_background_poller:
        poller_task = asyncio.create_task(poll_forever())

    yield

    if poller_task:
        poller_task.cancel()


app = FastAPI(
    title="WatchAgent Weather Monitor",
    description="Weather monitoring API with notable event detection.",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(router)