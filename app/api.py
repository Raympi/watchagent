from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import NotableEvent, WeatherReading
from app.poller import poll_once

router = APIRouter()


@router.get("/health")
def health(db: Session = Depends(get_db)):
    readings_stored = db.query(WeatherReading).count()
    events_stored = db.query(NotableEvent).count()

    return {
        "status": "ok",
        "readings_stored": readings_stored,
        "events_stored": events_stored,
    }


@router.get("/readings")
def get_readings(
    city: str | None = None,
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(WeatherReading)

    if city:
        query = query.filter(WeatherReading.city == city)

    readings = (
        query.order_by(desc(WeatherReading.observed_at))
        .limit(limit)
        .all()
    )

    return {"readings": readings}


@router.get("/events")
def get_events(
    city: str | None = None,
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(NotableEvent)

    if city:
        query = query.filter(NotableEvent.city == city)

    events = (
        query.order_by(desc(NotableEvent.observed_at))
        .limit(limit)
        .all()
    )

    return {"events": events}


@router.post("/poll")
async def poll(db: Session = Depends(get_db)):
    result = await poll_once(db)
    return result