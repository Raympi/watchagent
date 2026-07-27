#!/usr/bin/env python3
"""
export_for_powerbi.py
Turns the WatchAgent SQLite database into clean, Power BI-ready CSV files.

Usage (from the watchagent repo root):
    python scripts/export_for_powerbi.py
    python scripts/export_for_powerbi.py --db data/watchagent.db --out bi_export

Zero dependencies — standard library only. No pip install needed.

Outputs (into the --out folder):
    readings.csv   one row per weather reading, plus derived columns for charting
    events.csv     one row per notable weather event (may be empty; that's fine)

Derived columns added to readings.csv (so Power BI charts are one click):
    observed_date   e.g. 2026-06-01   (for the trend-over-time axis)
    observed_hour   0-23              (for time-of-day analysis)
    weather_desc    plain-English label for weather_code (WMO mapping)
"""

import argparse
import csv
import os
import sqlite3
import sys
from datetime import datetime

# WMO weather-code -> plain English. The WatchAgent README lists mapping these
# as a known limitation, so filling it here is a genuine improvement and gives
# the dashboard a clean categorical field to break down by.
WMO = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Depositing rime fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    56: "Light freezing drizzle", 57: "Dense freezing drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    66: "Light freezing rain", 67: "Heavy freezing rain",
    71: "Slight snowfall", 73: "Moderate snowfall", 75: "Heavy snowfall",
    77: "Snow grains",
    80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
    85: "Slight snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm w/ slight hail", 99: "Thunderstorm w/ heavy hail",
}


def find_table(cur, must_contain):
    """Find a table whose name contains a keyword, so we don't hard-code names."""
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    names = [r[0] for r in cur.fetchall()]
    for n in names:
        if must_contain in n.lower():
            return n
    return None


def columns(cur, table):
    cur.execute(f"PRAGMA table_info({table})")
    return [r[1] for r in cur.fetchall()]


def parse_dt(value):
    if not value:
        return None
    text = str(value).replace("Z", "").replace("T", " ").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(text[: len(fmt) + 4], fmt)
        except ValueError:
            continue
    return None


def export_readings(cur, table, out_dir):
    cols = columns(cur, table)
    cur.execute(f"SELECT * FROM {table} ORDER BY observed_at")
    rows = cur.fetchall()

    obs_i = cols.index("observed_at") if "observed_at" in cols else None
    code_i = cols.index("weather_code") if "weather_code" in cols else None

    out_path = os.path.join(out_dir, "readings.csv")
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols + ["observed_date", "observed_hour", "weather_desc"])
        for r in rows:
            dt = parse_dt(r[obs_i]) if obs_i is not None else None
            date_s = dt.strftime("%Y-%m-%d") if dt else ""
            hour_s = dt.hour if dt else ""
            desc = WMO.get(r[code_i], "Unknown") if code_i is not None else ""
            w.writerow(list(r) + [date_s, hour_s, desc])
    return len(rows), out_path


def export_events(cur, table, out_dir):
    if table is None:
        # No events table found — write an empty file with a header note
        out_path = os.path.join(out_dir, "events.csv")
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["(no events table found)"])
        return 0, out_path
    cols = columns(cur, table)
    cur.execute(f"SELECT * FROM {table} ORDER BY observed_at")
    rows = cur.fetchall()
    out_path = os.path.join(out_dir, "events.csv")
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)
    return len(rows), out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/watchagent.db", help="Path to the SQLite DB")
    ap.add_argument("--out", default="bi_export", help="Output folder for CSVs")
    args = ap.parse_args()

    if not os.path.exists(args.db):
        sys.exit(
            f"ERROR: database not found at '{args.db}'.\n"
            "Run WatchAgent first (or the backfill script) so the DB exists, "
            "then re-run this. You can also pass --db <path>."
        )

    os.makedirs(args.out, exist_ok=True)
    con = sqlite3.connect(args.db)
    cur = con.cursor()

    readings_tbl = find_table(cur, "reading")
    events_tbl = find_table(cur, "event")
    if not readings_tbl:
        sys.exit("ERROR: no readings table found in the database.")

    n_read, p_read = export_readings(cur, readings_tbl, args.out)
    n_evt, p_evt = export_events(cur, events_tbl, args.out)
    con.close()

    print(f"Exported {n_read} readings -> {p_read}")
    print(f"Exported {n_evt} events   -> {p_evt}")
    if n_read < 100:
        print(
            "\nHEADS UP: fewer than 100 readings. That's thin for a dashboard.\n"
            "Run backfill_history.py to load real historical weather first."
        )


if __name__ == "__main__":
    main()
