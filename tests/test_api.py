from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models import NotableEvent, WeatherReading


SQLALCHEMY_DATABASE_URL = "sqlite:///./test_api.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


client = TestClient(app)


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def test_health_returns_required_shape():
    response = client.get("/health")

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "ok"
    assert "readings_stored" in body
    assert "events_stored" in body


def test_readings_returns_required_shape_for_seeded_dataset():
    db = TestingSessionLocal()

    reading = WeatherReading(
        city="Ottawa",
        observed_at=datetime(2026, 6, 1, 12, 0, 0),
        temperature_2m=22.0,
        apparent_temperature=24.0,
        precipitation=0.0,
        wind_speed_10m=12.0,
        weather_code=0,
    )

    db.add(reading)
    db.commit()
    db.close()

    response = client.get("/readings?city=Ottawa&limit=50")

    assert response.status_code == 200

    body = response.json()

    assert "readings" in body
    assert len(body["readings"]) == 1
    assert body["readings"][0]["city"] == "Ottawa"
    assert body["readings"][0]["temperature_2m"] == 22.0


def test_events_returns_required_shape_for_seeded_dataset():
    db = TestingSessionLocal()

    event = NotableEvent(
        city="Ottawa",
        event_type="high_wind",
        severity="medium",
        observed_at=datetime(2026, 6, 1, 12, 0, 0),
        summary="High wind detected in Ottawa",
        reason="Wind speed exceeded threshold.",
        temperature_2m=22.0,
        apparent_temperature=24.0,
        precipitation=0.0,
        wind_speed_10m=46.0,
        weather_code=0,
    )

    db.add(event)
    db.commit()
    db.close()

    response = client.get("/events?city=Ottawa&limit=50")

    assert response.status_code == 200

    body = response.json()

    assert "events" in body
    assert len(body["events"]) == 1
    assert body["events"][0]["city"] == "Ottawa"
    assert body["events"][0]["event_type"] == "high_wind"