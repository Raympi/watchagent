# WatchAgent: Weather Monitor & AI Assistant

WatchAgent is a Python service that monitors live weather for Ottawa, Toronto, and Vancouver. It collects current weather readings from Open-Meteo, stores only new readings, detects notable weather events, and exposes the data through an HTTP API.

The main idea is simple:

> Collect weather data, decide what is worth noticing, store it, and make it available through an API.

---

## Features

* Polls live weather from Open-Meteo
* Monitors Ottawa, Toronto, and Vancouver
* Stores readings in SQLite
* Prevents duplicate readings for the same city and timestamp
* Detects notable events such as high wind, heavy precipitation, unusual heat/cold, and rapid temperature changes
* Exposes `/health`, `/readings`, and `/events` API endpoints
* Includes unit tests
* Runs with Docker Compose
* Includes a `.cursor/` setup with rules, an agent, and a data analysis skill

---

## Cities Monitored

| City      | Latitude | Longitude |
| --------- | -------: | --------: |
| Ottawa    |    45.42 |    -75.69 |
| Toronto   |    43.70 |    -79.42 |
| Vancouver |    49.25 |   -123.12 |

For each city, the service fetches:

* temperature
* apparent temperature
* precipitation
* wind speed
* weather code

---

## Architecture

```text
Open-Meteo API
      |
      v
weather_client.py
      |
      v
poller.py
      |
      +----> event_detection.py
      |
      v
SQLite database
      |
      v
FastAPI API
```

### How it works

1. `weather_client.py` fetches current weather from Open-Meteo.
2. `poller.py` loops through the three cities and stores new readings.
3. The database prevents duplicate city/timestamp readings.
4. `event_detection.py` checks whether a new reading is notable.
5. FastAPI exposes the stored readings and events through HTTP endpoints.

---

## Project Structure

```text
watchagent/
  app/
    main.py              # Starts the FastAPI app
    api.py               # API endpoints
    config.py            # App settings
    database.py          # Database connection
    models.py            # Database tables
    weather_client.py    # Open-Meteo API client
    poller.py            # Polling and storage workflow
    event_detection.py   # Notable event detection logic

  tests/
    test_api.py
    test_deduplication.py
    test_event_detection.py

  .cursor/
    rules/
    agents/
    skills/

  .github/workflows/
    ci.yml

  Dockerfile
  docker-compose.yml
  requirements.txt
  pytest.ini
  .env.example
  README.md
```

---

## Technology Choices

### FastAPI

FastAPI was chosen because it is simple, fast, and automatically creates interactive API documentation at:

```text
http://localhost:8000/docs
```

It also makes it easy to define clean API endpoints and validate query parameters.

### SQLite

SQLite was chosen because this project only monitors three cities and does not need a full database server. It also works well with Docker and keeps the setup simple.

### SQLAlchemy

SQLAlchemy is used to define database tables and interact with SQLite from Python.

### httpx

`httpx` is used to make HTTP requests to Open-Meteo.

### pytest

`pytest` is used for testing event detection, deduplication, and API response shapes.

### Docker

Docker is used so the project can run on another machine without manually setting up Python, a virtual environment, or dependencies.

---

## Setup Locally

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it.

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the app:

```bash
uvicorn app.main:app --reload
```

Open:

```text
http://localhost:8000/docs
```

---

## Run with Docker

Create the `.env` file:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Start the service:

```bash
docker compose up --build
```

Open:

```text
http://localhost:8000/docs
```

Stop the service:

```bash
docker compose down
```

The SQLite database is stored in:

```text
data/watchagent.db
```

This folder is mounted into the Docker container so the database persists across restarts.

---

## Environment Variables

`.env.example`:

```env
DATABASE_URL=sqlite:///./data/watchagent.db
POLL_INTERVAL_SECONDS=300
ENABLE_BACKGROUND_POLLER=true
```

| Variable                   | Purpose                              |
| -------------------------- | ------------------------------------ |
| `DATABASE_URL`             | Location of the SQLite database      |
| `POLL_INTERVAL_SECONDS`    | How often the background poller runs |
| `ENABLE_BACKGROUND_POLLER` | Turns automatic polling on or off    |

No API keys are needed.

---

## API Endpoints

### `GET /health`

Returns basic service status.

Example:

```bash
curl http://localhost:8000/health
```

Example response:

```json
{
  "status": "ok",
  "readings_stored": 3,
  "events_stored": 0
}
```

---

### `GET /readings`

Returns stored weather readings.

Optional query parameters:

* `city`
* `limit`

Example:

```bash
curl "http://localhost:8000/readings?city=Ottawa&limit=10"
```

Example response shape:

```json
{
  "readings": [
    {
      "id": 1,
      "city": "Ottawa",
      "observed_at": "2026-06-01T21:00:00",
      "temperature_2m": 18.4,
      "apparent_temperature": 18.1,
      "precipitation": 0.0,
      "wind_speed_10m": 12.2,
      "weather_code": 0,
      "created_at": "2026-06-01T21:05:00"
    }
  ]
}
```

---

### `GET /events`

Returns stored notable weather events.

Optional query parameters:

* `city`
* `limit`

Example:

```bash
curl "http://localhost:8000/events?city=Ottawa&limit=10"
```

Example response shape:

```json
{
  "events": [
    {
      "id": 1,
      "city": "Ottawa",
      "event_type": "high_wind",
      "severity": "medium",
      "observed_at": "2026-06-01T21:00:00",
      "summary": "High wind detected in Ottawa",
      "reason": "Wind speed reached 46.0 km/h. The city-specific threshold is 45 km/h.",
      "temperature_2m": 18.4,
      "apparent_temperature": 18.1,
      "precipitation": 0.0,
      "wind_speed_10m": 46.0,
      "weather_code": 0,
      "created_at": "2026-06-01T21:05:00"
    }
  ]
}
```

---

### `POST /poll`

Runs one manual polling cycle.

Example:

```bash
curl -X POST http://localhost:8000/poll
```

Example response:

```json
{
  "stored_readings": 3,
  "stored_events": 0,
  "skipped_duplicates": 0,
  "failed_cities": []
}
```

This endpoint is useful for testing because it lets you trigger a poll immediately instead of waiting for the background interval.

---

## Event Detection

The event detection logic is in:

```text
app/event_detection.py
```

The service currently detects:

| Event Type                 | Meaning                                                        |
| -------------------------- | -------------------------------------------------------------- |
| `high_wind`                | Wind speed is above the city threshold                         |
| `heavy_precipitation`      | Precipitation is above the city threshold                      |
| `unusual_heat`             | Temperature is unusually high for that city                    |
| `unusual_cold`             | Temperature is unusually cold for that city                    |
| `feels_like_gap`           | Apparent temperature is very different from actual temperature |
| `severe_weather_code`      | Open-Meteo reports a severe weather code                       |
| `rapid_temperature_change` | Temperature changed sharply compared to the previous reading   |

The thresholds are city-specific because the same condition can mean different things in different places. For example, a hot day in Vancouver can be more notable at a lower temperature than a hot day in Toronto.

Each event stores:

* city
* event type
* severity
* timestamp
* summary
* reason
* original weather values

This makes every event easy to understand from the API response alone.

---

## Deduplication

Open-Meteo updates current readings roughly once per hour. Since WatchAgent can poll more often than that, the same reading may appear multiple times.

To prevent duplicates, the database has a unique constraint on:

```text
city + observed_at
```

That means the same city cannot store the same weather timestamp twice.

If a duplicate is found, the poller rolls back that insert, counts it as a skipped duplicate, and continues.

---

## Error Handling

Each city is polled independently.

If one city fails, the whole poll does not crash. The poller:

* rolls back partial database work
* logs the failed city
* adds the city to `failed_cities`
* continues with the other cities

This makes the service more reliable because one failed API request does not stop the entire monitoring cycle.

---

## Running Tests

Run:

```bash
pytest
```

The tests cover:

| Test File                 | What It Checks                                               |
| ------------------------- | ------------------------------------------------------------ |
| `test_event_detection.py` | Events fire when expected and do not fire for normal weather |
| `test_deduplication.py`   | Duplicate readings are not stored                            |
| `test_api.py`             | API endpoints return the expected structure                  |

The weather API is mocked in tests, so tests do not rely on the live Open-Meteo service.

Expected result:

```text
9 passed
```

---

## CI Pipeline

GitHub Actions runs on pushes to `main`.

The CI pipeline has two jobs:

1. Test

   * installs dependencies
   * runs `pytest`

2. Build

   * builds the Docker image

This verifies that the project works on a clean machine.

---

## Cursor Setup

The project includes a `.cursor/` folder because the challenge evaluates the Cursor setup.

### Rules

The rules are in:

```text
.cursor/rules/
```

They define project-specific instructions for:

* poller error handling
* event record structure
* deduplication behavior
* event detection expectations

### Agent

The custom agent is:

```text
.cursor/agents/event-detection-reviewer.md
```

It reviews event detection logic and checks whether events are useful, city-aware, not too noisy, and covered by tests.

### Skill

The data analysis skill is:

```text
.cursor/skills/analyze_weather_data.py
```

It queries the SQLite database and returns structured JSON summaries.

Examples:

```bash
python .cursor/skills/analyze_weather_data.py --mode counts
python .cursor/skills/analyze_weather_data.py --mode recent --limit 10
python .cursor/skills/analyze_weather_data.py --mode compare
```

It can summarize:

* readings by city
* events by city
* events by type
* recent readings and events
* per-city weather averages

---

## Known Limitations

Possible future improvements:

* add cross-city comparisons
* add event cooldowns to avoid repeated alerts
* map all WMO weather codes to plain-English descriptions
* add database migrations
* add a simple dashboard frontend
* improve the analysis skill with more trend summaries

---

## Final Checks Before Submission

Before submitting, confirm:

```bash
pytest
```

passes, and:

```bash
docker compose up --build
```

starts the API successfully.

Then check:

```text
http://localhost:8000/health
```

and:

```text
http://localhost:8000/docs
```

Also make sure:

* `.cursor/` is committed
* `.env.example` is committed
* `.env` is not committed
* GitHub Actions passes on `main`

## Data Insights Dashboard (Power BI)

A Power BI dashboard visualizing the weather data this pipeline collects for Ottawa, Toronto, and Vancouver — the end-to-end story: **pipeline collects the data ? dashboard turns it into insight.**

**File:** dashboard/dashboard.pbix (open in Power BI Desktop) · **Preview:** dashboard/dashboard-preview.png

![Dashboard preview](dashboard/dashboard-preview.png)

**What it shows:** temperature trend over time per city, average wind speed by city, total readings collected, and a city filter.

**Key insights:**
- Across May–July 2026, all three cities warmed steadily; Toronto and Ottawa ran warmest by mid-July while Vancouver stayed cooler and more stable.
- Average wind speed was highest in Toronto, making it the windiest of the three.
- Vancouver's tighter temperature range suggests its monitoring thresholds should sit lower than Ontario's.
