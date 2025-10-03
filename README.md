# YouTube Watch History – Privacy Analysis Case Study

This repository contains a **Python script** that analyzes personal YouTube watch history data (exported via **Google Takeout**) in order to generate privacy-focused insights.  
It is a **practical exercise** carried out as part of my Master's degree in **Cybersecurity and Privacy**.

## Privacy relevance

- Even without content, the **timing of video consumption** reveals:

  - Sleep/wake cycles
  - Time-zone or travel information
  - Intensity of usage patterns

- Such derived attributes may not seem sensitive at first, but can lead to:
  - **Behavioral profiling**
  - **Re-identification** of anonymized datasets
  - Violation of the principle of **purpose limitation** under GDPR

This case study illustrates why **responsible data collection and analysis** are essential in both research and industry.

---

## Purpose of the project

- **Case study in privacy**:  
  The project explores how apparently simple data, such as YouTube watch timestamps, can be used to reveal hidden attributes about an individual.

  - **Attribute disclosure**: routines, daily activity cycles, time-zone habits.
  - **Identity disclosure**: unique behavioral patterns that can re-identify a person even if explicit identifiers are removed.

- **Why this matters**:  
  Studying **data minimization** and the risks of **secondary use of personal data** is crucial in cybersecurity, compliance (e.g. GDPR), and privacy engineering. This repository shows how easy it is to infer sensitive information from metadata that many people consider harmless.

---

## What the code does

- Loads the file `watch-history.json` exported from **Google Takeout**.
- Filters the data to include only real video views (including Shorts, excluding ads).
- Aggregates play counts by **hour of the day (UTC)**.
- Produces:
  - `daily_hour_counts.csv` → full table of videos per date/hour
  - `per_hour_stats.csv` → mean & standard deviation per hour
  - `mean_per_hour_hist.png` → histogram of mean videos/day per hour (with global mean line)
  - (optional) “no-zero-days” variant to see the effect of excluding inactive days

This is a **minimal reproducible analysis** using Python 3.8+, `pandas`, `numpy`, and `matplotlib`.

---

## How to run

```bash
# Install dependencies
pip install numpy pandas matplotlib

# Run the script
python youtube_hourly_plots_UTC.py
```
