from datetime import datetime

import httpx


CITIES = {
    "Ottawa": {"latitude": 45.42, "longitude": -75.69},
    "Toronto": {"latitude": 43.70, "longitude": -79.42},
    "Vancouver": {"latitude": 49.25, "longitude": -123.12},
}


OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


class WeatherClientError(Exception):
    pass


async def fetch_current_weather(city: str) -> dict:
    if city not in CITIES:
        raise ValueError(f"Unsupported city: {city}")

    coordinates = CITIES[city]

    params = {
        "latitude": coordinates["latitude"],
        "longitude": coordinates["longitude"],
        "current": [
            "temperature_2m",
            "apparent_temperature",
            "precipitation",
            "wind_speed_10m",
            "weather_code",
        ],
        "wind_speed_unit": "kmh",
        "timezone": "auto",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(OPEN_METEO_URL, params=params)

    if response.status_code != 200:
        raise WeatherClientError(
            f"Open-Meteo request failed for {city}: HTTP {response.status_code}"
        )

    data = response.json()
    current = data.get("current")

    if not current:
        raise WeatherClientError(f"Open-Meteo response missing current data for {city}")

    return {
        "city": city,
        "observed_at": datetime.fromisoformat(current["time"]),
        "temperature_2m": float(current["temperature_2m"]),
        "apparent_temperature": float(current["apparent_temperature"]),
        "precipitation": float(current["precipitation"]),
        "wind_speed_10m": float(current["wind_speed_10m"]),
        "weather_code": int(current["weather_code"]),
    }


async def fetch_all_cities() -> list[dict]:
    readings = []

    for city in CITIES:
        reading = await fetch_current_weather(city)
        readings.append(reading)

    return readings