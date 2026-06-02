from datetime import UTC, datetime

from sqlalchemy import DateTime, Float, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class WeatherReading(Base):
    __tablename__ = "weather_readings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    city: Mapped[str] = mapped_column(String, index=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime, index=True)

    temperature_2m: Mapped[float] = mapped_column(Float)
    apparent_temperature: Mapped[float] = mapped_column(Float)
    precipitation: Mapped[float] = mapped_column(Float)
    wind_speed_10m: Mapped[float] = mapped_column(Float)
    weather_code: Mapped[int] = mapped_column(Integer)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("city", "observed_at", name="uq_city_observed_at"),
    )


class NotableEvent(Base):
    __tablename__ = "notable_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    city: Mapped[str] = mapped_column(String, index=True)
    event_type: Mapped[str] = mapped_column(String, index=True)
    severity: Mapped[str] = mapped_column(String)

    observed_at: Mapped[datetime] = mapped_column(DateTime, index=True)

    summary: Mapped[str] = mapped_column(String)
    reason: Mapped[str] = mapped_column(String)

    temperature_2m: Mapped[float] = mapped_column(Float)
    apparent_temperature: Mapped[float] = mapped_column(Float)
    precipitation: Mapped[float] = mapped_column(Float)
    wind_speed_10m: Mapped[float] = mapped_column(Float)
    weather_code: Mapped[int] = mapped_column(Integer)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))