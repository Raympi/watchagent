# WatchAgent Weather Insights — BI Dashboard Build Guide

This is the everything-you-need guide to turn your WatchAgent data into a Power BI dashboard that's honest on a resume. Two scripts do the data prep; you do the ~40-minute click-through in Power BI.

---

## Step 0 — Get enough real data (do this first)

A dashboard needs weeks of data, not one poll. Two honest ways to get there:

- **Backfill (recommended, fast):** pulls real historical hourly weather for your three cities from Open-Meteo's archive into your WatchAgent DB.
  ```
  # from the watchagent repo root, venv active
  python scripts/backfill_history.py
  ```
  Defaults to ~3 months ending a week ago (the archive lags real time). Override with `--start 2026-01-01 --end 2026-06-30`.

- **Or let the poller run** for several days so live readings accumulate. Slower, and you'll have far less history.

Either way, the data is genuine Open-Meteo weather for Ottawa, Toronto, and Vancouver — nothing invented.

## Step 1 — Export to clean CSVs

```
python scripts/export_for_powerbi.py
```
Produces `bi_export/readings.csv` and `bi_export/events.csv`. The readings file already has `observed_date`, `observed_hour`, and `weather_desc` columns so the charts are one click each.

---

## Step 2 — Build the dashboard in Power BI Desktop

Power BI Desktop is free on Windows (Microsoft Store). Open it, then:

**Load the data**
1. Home → Get data → Text/CSV → pick `bi_export/readings.csv` → Load.
2. Repeat for `events.csv` (skip if it's empty).
3. In the Data pane, click `observed_date` and set its type to Date; set `temperature_2m`, `precipitation`, `wind_speed_10m` to Decimal number.

Aim for **one clean page, four visuals**. Quality over quantity — a bank screener would rather see four tight visuals with a written takeaway than twelve noisy ones.

**Visual 1 — Trend over time (line chart)**
- Visual: Line chart. X axis = `observed_date`. Y axis = Average of `temperature_2m`. Legend = `city`.
- This shows the time-series skill: three cities' temperature over the period.

**Visual 2 — Comparison across cities (bar chart)**
- Visual: Clustered bar chart. Y axis = `city`. X axis = Average of `wind_speed_10m` (or Max of `temperature_2m`).
- This is your "breakdown across categories" visual.

**Visual 3 — Headline KPI (card)**
- Visual: Card. Field = Count of `id` from readings → rename it "Readings Collected".
- Add two more cards if space: Count of distinct `city` ("Cities Monitored" = 3), and a card off the events table = Count of `id` ("Notable Events Detected").
- *Honest note:* the "deduplicated/rejected records" idea from earlier isn't stored in the DB (it's only a per-poll counter), so don't claim it as a KPI. "Readings Collected" and "Notable Events Detected" are both real and stored — use those.

**Visual 4 — Slicer (interactivity)**
- Visual: Slicer. Field = `city`. This makes the whole page filterable — the interactivity that separates a dashboard from a static chart.
- Optional second slicer on `observed_date` for a date range.

**Polish (5 minutes)**
- Title the page "WatchAgent — Weather Insights (Ottawa · Toronto · Vancouver)".
- One consistent color per city across visuals (Format → Data colors).
- A text box at the bottom for your written insight (Step 3).

---

## Step 3 — Write the insight (this is the part that actually matters)

BMO's posting hammers "data storytelling" and "actionable insights." A chart with no interpretation reads as a student exercise; a chart plus a takeaway reads as the skill they're buying. Add a text box with 2–3 sentences of *real* observations from YOUR data. Template to adapt once you see your numbers:

> Over [period], [City] showed the widest temperature swing ([X]° to [Y]°), while [City] stayed most stable. Wind speed peaked in [City] at [Z] km/h, aligning with the [N] high-wind events detected there. For monitoring, [City] is the outlier worth closer thresholds.

Fill every bracket with an actual number off your dashboard. That sentence is what most applicants skip.

---

## Step 4 — Publish so the resume link resolves

Pick one:
- **Power BI:** File → Export → PDF, and commit both the `.pbix` and the PDF to a new `watchagent/dashboard/` folder (or a small standalone repo). The `.pbix` proves you built it; the PDF lets anyone view it without Power BI.
- Add a screenshot of the dashboard to the repo README so it's visible on GitHub at a glance.

---

## Fallbacks

- **On a Mac / no Windows?** Power BI Desktop is Windows-only. Use **Looker Studio** (free, browser-based): upload `readings.csv` as a data source and build the same four charts. Tell whoever writes your resume to swap "Power BI" → "Looker Studio" so the wording stays true.
- **No BI tool at all?** Excel can do it (PivotCharts + a Slicer), but it carries less weight than Power BI at a bank — use only as a last resort.

---

## The honesty checklist (same rule as the Playwright suite)

Before this goes on a resume that gets sent, all of these must be true:
- [ ] Real data loaded (backfill run or poller accumulated) — not 3 rows
- [ ] Four visuals built: trend line, city comparison, KPI card(s), slicer
- [ ] 2–3 sentences of written insight with real numbers
- [ ] Dashboard file/PDF/screenshot pushed to GitHub so the link resolves

One nuance to hand your resume writer: this dashboard uses WatchAgent's cities, schema, source, and database, but if you backfilled via the archive API, the phrase "data collected by my WatchAgent pipeline" is slightly generous. Cleaner wording: "a Power BI dashboard on weather data from my WatchAgent project (Open-Meteo, three cities)." Accurate, still tells the pipeline→dashboard story.
