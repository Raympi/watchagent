from datetime import datetime

from app.event_detection import detect_events
from app.models import WeatherReading


def make_current_reading(
    city="Ottawa",
    temperature_2m=10.0,
    apparent_temperature=10.0,
    precipitation=0.0,
    wind_speed_10m=10.0,
    weather_code=0,
):
    return {
        "city": city,
        "observed_at": datetime(2026, 6, 1, 12, 0, 0),
        "temperature_2m": temperature_2m,
        "apparent_temperature": apparent_temperature,
        "precipitation": precipitation,
        "wind_speed_10m": wind_speed_10m,
        "weather_code": weather_code,
    }


def test_high_wind_event_fires_for_city_threshold():
    current = make_current_reading(
        city="Ottawa",
        wind_speed_10m=46.0,
    )

    events = detect_events(city="Ottawa", current=current, previous=None)

    assert len(events) == 1
    assert events[0]["event_type"] == "high_wind"
    assert events[0]["severity"] == "medium"
    assert "city-specific threshold" in events[0]["reason"]


def test_heavy_precipitation_event_fires():
    current = make_current_reading(
        city="Toronto",
        precipitation=4.5,
    )

    events = detect_events(city="Toronto", current=current, previous=None)

    assert len(events) == 1
    assert events[0]["event_type"] == "heavy_precipitation"


def test_rapid_temperature_change_event_fires_against_previous_reading():
    previous = WeatherReading(
        city="Ottawa",
        observed_at=datetime(2026, 6, 1, 11, 0, 0),
        temperature_2m=10.0,
        apparent_temperature=10.0,
        precipitation=0.0,
        wind_speed_10m=10.0,
        weather_code=0,
    )

    current = make_current_reading(
        city="Ottawa",
        temperature_2m=17.0,
    )

    events = detect_events(city="Ottawa", current=current, previous=previous)

    assert len(events) == 1
    assert events[0]["event_type"] == "rapid_temperature_change"
    assert "increased by 7.0°C" in events[0]["reason"]


def test_normal_weather_does_not_fire_event():
    current = make_current_reading(
        city="Ottawa",
        temperature_2m=12.0,
        apparent_temperature=11.0,
        precipitation=0.0,
        wind_speed_10m=12.0,
        weather_code=0,
    )

    events = detect_events(city="Ottawa", current=current, previous=None)

    assert events == []


def test_severe_weather_code_event_fires():
    current = make_current_reading(
        city="Vancouver",
        weather_code=95,
    )

    events = detect_events(city="Vancouver", current=current, previous=None)

    assert len(events) == 1
    assert events[0]["event_type"] == "severe_weather_code"
    assert events[0]["severity"] == "high"
    assert "Thunderstorm" in events[0]["summary"]