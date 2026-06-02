import asyncio
import logging

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.event_detection import detect_events
from app.models import NotableEvent, WeatherReading
from app.weather_client import CITIES, fetch_current_weather

logger = logging.getLogger(__name__)


async def poll_once(db: Session) -> dict:
    stored_readings = 0
    stored_events = 0
    skipped_duplicates = 0
    failed_cities = []

    for city in CITIES:
        try:
            current = await fetch_current_weather(city)

            previous = (
                db.query(WeatherReading)
                .filter(WeatherReading.city == city)
                .order_by(WeatherReading.observed_at.desc())
                .first()
            )

            reading = WeatherReading(**current)
            db.add(reading)

            try:
                db.commit()
                db.refresh(reading)
                stored_readings += 1
            except IntegrityError:
                db.rollback()
                skipped_duplicates += 1
                continue

            events = detect_events(city=city, current=current, previous=previous)

            for event_data in events:
                event = NotableEvent(**event_data)
                db.add(event)

            db.commit()
            stored_events += len(events)

        except Exception as error:
            db.rollback()
            failed_cities.append(city)
            logger.warning("Polling failed for %s: %s", city, error)

    result = {
        "stored_readings": stored_readings,
        "stored_events": stored_events,
        "skipped_duplicates": skipped_duplicates,
        "failed_cities": failed_cities,
    }

    logger.info("Poll completed: %s", result)
    return result


async def poll_forever() -> None:
    logger.info(
        "Background poller started with interval=%s seconds",
        settings.poll_interval_seconds,
    )

    while True:
        db = SessionLocal()

        try:
            await poll_once(db)
        finally:
            db.close()

        await asyncio.sleep(settings.poll_interval_seconds)