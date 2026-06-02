from datetime import datetime
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import WeatherReading
from app.poller import poll_once


SQLALCHEMY_DATABASE_URL = "sqlite:///./test_deduplication.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


@pytest.fixture()
def db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()


def fake_reading(city: str):
    return {
        "city": city,
        "observed_at": datetime(2026, 6, 1, 12, 0, 0),
        "temperature_2m": 20.0,
        "apparent_temperature": 21.0,
        "precipitation": 0.0,
        "wind_speed_10m": 10.0,
        "weather_code": 0,
    }


@pytest.mark.asyncio
async def test_same_timestamp_is_only_stored_once_per_city(db):
    async def fake_fetch(city: str):
        return fake_reading(city)

    with patch(
        "app.poller.fetch_current_weather",
        new=AsyncMock(side_effect=fake_fetch),
    ):
        first_result = await poll_once(db)
        second_result = await poll_once(db)

    stored_readings = db.query(WeatherReading).count()

    assert first_result["stored_readings"] == 3
    assert second_result["stored_readings"] == 0
    assert second_result["skipped_duplicates"] == 3
    assert stored_readings == 3