from app.models import WeatherReading


CITY_THRESHOLDS = {
    "Ottawa": {
        "high_wind_kmh": 45,
        "heavy_precip_mm": 4,
        "rapid_temp_change_c": 6,
        "hot_temp_c": 31,
        "cold_temp_c": -18,
        "feels_like_gap_c": 8,
    },
    "Toronto": {
        "high_wind_kmh": 45,
        "heavy_precip_mm": 4,
        "rapid_temp_change_c": 6,
        "hot_temp_c": 32,
        "cold_temp_c": -15,
        "feels_like_gap_c": 8,
    },
    "Vancouver": {
        "high_wind_kmh": 50,
        "heavy_precip_mm": 6,
        "rapid_temp_change_c": 5,
        "hot_temp_c": 27,
        "cold_temp_c": -5,
        "feels_like_gap_c": 7,
    },
}


SEVERE_WEATHER_CODES = {
    45: "Fog",
    48: "Depositing rime fog",
    75: "Heavy snow fall",
    77: "Snow grains",
    85: "Snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


def detect_events(
    city: str,
    current: dict,
    previous: WeatherReading | None,
) -> list[dict]:
    """
    Decide whether the current weather reading is notable.

    The goal is not to alert on every uncomfortable condition.
    The goal is to catch readings that are unusual, disruptive,
    or meaningfully different from the previous reading.
    """

    events = []
    thresholds = CITY_THRESHOLDS[city]

    wind_speed = current["wind_speed_10m"]
    precipitation = current["precipitation"]
    temperature = current["temperature_2m"]
    apparent_temperature = current["apparent_temperature"]
    weather_code = current["weather_code"]

    if wind_speed >= thresholds["high_wind_kmh"]:
        severity = "high" if wind_speed >= thresholds["high_wind_kmh"] + 15 else "medium"

        events.append(
            build_event(
                city=city,
                current=current,
                event_type="high_wind",
                severity=severity,
                summary=f"High wind detected in {city}",
                reason=(
                    f"Wind speed reached {wind_speed:.1f} km/h. "
                    f"The city-specific threshold is {thresholds['high_wind_kmh']} km/h."
                ),
            )
        )

    if precipitation >= thresholds["heavy_precip_mm"]:
        severity = "high" if precipitation >= thresholds["heavy_precip_mm"] * 2 else "medium"

        events.append(
            build_event(
                city=city,
                current=current,
                event_type="heavy_precipitation",
                severity=severity,
                summary=f"Heavy precipitation detected in {city}",
                reason=(
                    f"Precipitation reached {precipitation:.1f} mm in the preceding hour. "
                    f"The city-specific threshold is {thresholds['heavy_precip_mm']} mm."
                ),
            )
        )

    if temperature >= thresholds["hot_temp_c"]:
        events.append(
            build_event(
                city=city,
                current=current,
                event_type="unusual_heat",
                severity="medium",
                summary=f"Unusually hot temperature detected in {city}",
                reason=(
                    f"Temperature reached {temperature:.1f}°C. "
                    f"The city-specific heat threshold is {thresholds['hot_temp_c']}°C."
                ),
            )
        )

    if temperature <= thresholds["cold_temp_c"]:
        events.append(
            build_event(
                city=city,
                current=current,
                event_type="unusual_cold",
                severity="medium",
                summary=f"Unusually cold temperature detected in {city}",
                reason=(
                    f"Temperature reached {temperature:.1f}°C. "
                    f"The city-specific cold threshold is {thresholds['cold_temp_c']}°C."
                ),
            )
        )

    feels_like_gap = abs(apparent_temperature - temperature)

    if feels_like_gap >= thresholds["feels_like_gap_c"]:
        events.append(
            build_event(
                city=city,
                current=current,
                event_type="feels_like_gap",
                severity="medium",
                summary=f"Large feels-like temperature gap detected in {city}",
                reason=(
                    f"Actual temperature is {temperature:.1f}°C, but apparent temperature is "
                    f"{apparent_temperature:.1f}°C. The gap is {feels_like_gap:.1f}°C."
                ),
            )
        )

    if weather_code in SEVERE_WEATHER_CODES:
        events.append(
            build_event(
                city=city,
                current=current,
                event_type="severe_weather_code",
                severity="high",
                summary=f"{SEVERE_WEATHER_CODES[weather_code]} detected in {city}",
                reason=(
                    f"Open-Meteo reported WMO weather code {weather_code}, "
                    f"which maps to: {SEVERE_WEATHER_CODES[weather_code]}."
                ),
            )
        )

    if previous is not None:
        temperature_change = temperature - previous.temperature_2m

        if abs(temperature_change) >= thresholds["rapid_temp_change_c"]:
            direction = "increased" if temperature_change > 0 else "dropped"

            events.append(
                build_event(
                    city=city,
                    current=current,
                    event_type="rapid_temperature_change",
                    severity="medium",
                    summary=f"Rapid temperature change detected in {city}",
                    reason=(
                        f"Temperature {direction} by {abs(temperature_change):.1f}°C "
                        f"since the previous stored reading. The city-specific threshold is "
                        f"{thresholds['rapid_temp_change_c']}°C."
                    ),
                )
            )

    return events


def build_event(
    city: str,
    current: dict,
    event_type: str,
    severity: str,
    summary: str,
    reason: str,
) -> dict:
    return {
        "city": city,
        "event_type": event_type,
        "severity": severity,
        "observed_at": current["observed_at"],
        "summary": summary,
        "reason": reason,
        **weather_fields(current),
    }


def weather_fields(current: dict) -> dict:
    return {
        "temperature_2m": current["temperature_2m"],
        "apparent_temperature": current["apparent_temperature"],
        "precipitation": current["precipitation"],
        "wind_speed_10m": current["wind_speed_10m"],
        "weather_code": current["weather_code"],
    }