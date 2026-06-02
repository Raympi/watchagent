import argparse
import json
import sqlite3
from pathlib import Path


DEFAULT_DB_PATH = Path("data/watchagent.db")


def connect(db_path: Path) -> sqlite3.Connection:
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database not found at {db_path}. Run the service first so readings can be collected."
        )

    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


def summarize_counts(connection: sqlite3.Connection) -> dict:
    cursor = connection.cursor()

    readings_by_city = cursor.execute(
        """
        SELECT city, COUNT(*) AS count
        FROM weather_readings
        GROUP BY city
        ORDER BY city
        """
    ).fetchall()

    events_by_city = cursor.execute(
        """
        SELECT city, COUNT(*) AS count
        FROM notable_events
        GROUP BY city
        ORDER BY city
        """
    ).fetchall()

    events_by_type = cursor.execute(
        """
        SELECT event_type, COUNT(*) AS count
        FROM notable_events
        GROUP BY event_type
        ORDER BY count DESC, event_type
        """
    ).fetchall()

    return {
        "readings_by_city": [dict(row) for row in readings_by_city],
        "events_by_city": [dict(row) for row in events_by_city],
        "events_by_type": [dict(row) for row in events_by_type],
    }


def summarize_recent_window(connection: sqlite3.Connection, limit: int) -> dict:
    cursor = connection.cursor()

    recent_readings = cursor.execute(
        """
        SELECT city, observed_at, temperature_2m, apparent_temperature,
               precipitation, wind_speed_10m, weather_code
        FROM weather_readings
        ORDER BY observed_at DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()

    recent_events = cursor.execute(
        """
        SELECT city, observed_at, event_type, severity, summary, reason
        FROM notable_events
        ORDER BY observed_at DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()

    return {
        "recent_readings": [dict(row) for row in recent_readings],
        "recent_events": [dict(row) for row in recent_events],
    }


def compare_cities(connection: sqlite3.Connection) -> dict:
    cursor = connection.cursor()

    rows = cursor.execute(
        """
        SELECT city,
               AVG(temperature_2m) AS avg_temperature_c,
               AVG(apparent_temperature) AS avg_apparent_temperature_c,
               AVG(precipitation) AS avg_precipitation_mm,
               AVG(wind_speed_10m) AS avg_wind_speed_kmh,
               MAX(wind_speed_10m) AS max_wind_speed_kmh,
               MAX(precipitation) AS max_precipitation_mm
        FROM weather_readings
        GROUP BY city
        ORDER BY city
        """
    ).fetchall()

    return {
        "city_comparison": [dict(row) for row in rows],
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyze WatchAgent stored weather readings and notable events."
    )
    parser.add_argument(
        "--db",
        default=str(DEFAULT_DB_PATH),
        help="Path to SQLite database. Default: data/watchagent.db",
    )
    parser.add_argument(
        "--mode",
        choices=["counts", "recent", "compare"],
        default="counts",
        help="Analysis mode to run.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Number of recent rows to return for recent mode.",
    )

    args = parser.parse_args()

    db_path = Path(args.db)
    connection = connect(db_path)

    try:
        if args.mode == "counts":
            result = summarize_counts(connection)
        elif args.mode == "recent":
            result = summarize_recent_window(connection, args.limit)
        else:
            result = compare_cities(connection)

        print(json.dumps(result, indent=2, default=str))
    finally:
        connection.close()


if __name__ == "__main__":
    main()