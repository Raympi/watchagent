#!/usr/bin/env python3
"""
backfill_history.py
Loads REAL historical weather for WatchAgent's three cities (Ottawa, Toronto,
Vancouver) from the Open-Meteo Archive API into the WatchAgent SQLite database.

Why this exists:
  WatchAgent polls *current* weather, so a fresh DB only has a few rows — not
  enough for a dashboard. This backfills genuine historical hourly readings from
  the same source (Open-Meteo) and the same cities, into the same database,
  respecting the city+observed_at uniqueness so nothing duplicates. The data is
  real observed weather, not invented.

Usage (from the watchagent repo root, venv active):
    python scripts/backfill_history.py
    python scripts/backfill_history.py --start 2026-01-01 --end 2026-06-30
    python scripts/backfill_history.py --db data/watchagent.db

Zero third-party dependencies — standard library only (urllib, sqlite3).
No API key required.

NOTE: the Archive API lags real time by ~5 days, so --end defaults to 7 days ago.
"""

import argparse
import json
import os
import sqlite3
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta

CITIES = {
    "Ottawa": (45.42, -75.69),
    "Toronto": (43.70, -79.42),
    "Vancouver": (49.25, -123.12),
}

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
HOURLY_VARS = [
    "temperature_2m",
    "apparent_temperature",
    "precipitation",
    "wind_speed_10m",
    "weather_code",
]


def ensure_table(cur):
    """Create the readings table if the DB is brand new. If WatchAgent already
    created it, this is a no-op and we simply insert into the existing table."""
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT NOT NULL,
            observed_at TEXT NOT NULL,
            temperature_2m REAL,
            apparent_temperature REAL,
            precipitation REAL,
            wind_speed_10m REAL,
            weather_code INTEGER,
            created_at TEXT,
            UNIQUE(city, observed_at)
        )
        """
    )


def existing_columns(cur):
    cur.execute("PRAGMA table_info(readings)")
    return {r[1] for r in cur.fetchall()}


def fetch_city(lat, lon, start, end):
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start,
        "end_date": end,
        "hourly": ",".join(HOURLY_VARS),
        "timezone": "auto",
    }
    url = ARCHIVE_URL + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "watchagent-backfill"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    default_end = (date.today() - timedelta(days=7)).isoformat()
    default_start = (date.today() - timedelta(days=97)).isoformat()  # ~3 months

    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/watchagent.db")
    ap.add_argument("--start", default=default_start, help="YYYY-MM-DD")
    ap.add_argument("--end", default=default_end, help="YYYY-MM-DD")
    args = ap.parse_args()

    os.makedirs(os.path.dirname(args.db) or ".", exist_ok=True)
    con = sqlite3.connect(args.db)
    cur = con.cursor()
    ensure_table(con.cursor())
    cols = existing_columns(cur)

    # Only insert into columns that actually exist in this DB
    insert_cols = [c for c in
                   ["city", "observed_at", "temperature_2m", "apparent_temperature",
                    "precipitation", "wind_speed_10m", "weather_code", "created_at"]
                   if c in cols]
    placeholders = ",".join("?" for _ in insert_cols)
    col_sql = ",".join(insert_cols)
    now = datetime.now().isoformat(timespec="seconds")

    total_new = 0
    for city, (lat, lon) in CITIES.items():
        print(f"Fetching {city} ({args.start} -> {args.end}) ...", flush=True)
        try:
            data = fetch_city(lat, lon, args.start, args.end)
        except Exception as e:  # one city failing shouldn't kill the run
            print(f"  ! {city} failed: {e}")
            continue

        hourly = data.get("hourly", {})
        times = hourly.get("time", [])
        series = {v: hourly.get(v, []) for v in HOURLY_VARS}
        city_new = 0
        for i, t in enumerate(times):
            row_map = {
                "city": city,
                "observed_at": t,  # e.g. "2026-01-01T00:00"
                "temperature_2m": series["temperature_2m"][i] if i < len(series["temperature_2m"]) else None,
                "apparent_temperature": series["apparent_temperature"][i] if i < len(series["apparent_temperature"]) else None,
                "precipitation": series["precipitation"][i] if i < len(series["precipitation"]) else None,
                "wind_speed_10m": series["wind_speed_10m"][i] if i < len(series["wind_speed_10m"]) else None,
                "weather_code": series["weather_code"][i] if i < len(series["weather_code"]) else None,
                "created_at": now,
            }
            values = [row_map[c] for c in insert_cols]
            # INSERT OR IGNORE respects the city+observed_at dedup constraint
            cur.execute(
                f"INSERT OR IGNORE INTO readings ({col_sql}) VALUES ({placeholders})",
                values,
            )
            city_new += cur.rowcount
        con.commit()
        print(f"  {city}: {city_new} new rows ({len(times)} fetched)")
        total_new += city_new

    cur.execute("SELECT COUNT(*) FROM readings")
    grand = cur.fetchone()[0]
    con.close()
    print(f"\nDone. Added {total_new} new readings. Database now holds {grand} total.")
    print("Next: python scripts/export_for_powerbi.py")


if __name__ == "__main__":
    main()
