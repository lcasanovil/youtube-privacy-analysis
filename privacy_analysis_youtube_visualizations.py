# youtube_hourly_plots_UTC.py
# ------------------------------------------------------------
# Read Google Takeout 'watch-history.json' and produce:
#   1) daily_hour_counts.csv  -> dates × [0..23] (#videos/day/hour in UTC)
#   2) per_hour_stats.csv     -> mean & std of videos/day for each hour (0..23)
#   3) mean_per_hour_hist.png -> bar chart of mean videos/day per hour (UTC)
#      with a horizontal line showing the overall (global) mean across hours.
#
# Additionally (optional but handy), the script produces a "no-zero-days" view:
#   4) per_hour_stats_nozero.csv
#   5) mean_per_hour_hist_nozero.png
#   This excludes dates with total 0 plays (reduces "noise" if your retention
#   contains many inactive days). It also prints how many days were excluded.
#
# * Python 3.8+ (UTC only, no local timezone conversions)
# * Shorts included; Google Ads excluded
# * Pure matplotlib (no seaborn)
#
# How to run:
#   python youtube_hourly_plots_UTC.py
#
# Install:
#   pip install numpy pandas matplotlib
#
# Notes:
# - "Mean videos/day per hour" is computed across the date range. Bars show the
#   per-hour mean (0..23). The dashed horizontal line is the overall mean of
#   those 24 hourly means (quick baseline).
# - The "no-zero-days" variant can increase means if you often have inactive
#   days; use it if you want to focus on days where you actually used YouTube.

import json
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict, Counter

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ===================== CONFIG =====================

INPUT_JSON = Path("watch-history.json")

# Filters
ONLY_VIDEO_WATCHES = True      # Count only video plays
INCLUDE_SHORTS = True          # Include 'youtube.com/shorts'
EXCLUDE_GOOGLE_ADS = True      # Exclude entries marked as "Google Ads"

# Outputs
CSV_COUNTS = "daily_hour_counts.csv"        # dates × [0..23]
CSV_STATS = "per_hour_stats.csv"            # mean & std per hour
PNG_HIST = "mean_per_hour_hist.png"         # main figure (bars + global mean)

# Optional: also generate a "no zero-activity days" version
GENERATE_NOZERO = True
CSV_STATS_NOZERO = "per_hour_stats_nozero.csv"
PNG_HIST_NOZERO = "mean_per_hour_hist_nozero.png"


# ===================== UTILITIES =====================

def parse_time_iso8601_utc(s: str) -> datetime:
    """Parse ISO8601 timestamps to timezone-aware datetime in UTC."""
    if not s:
        return None
    s = s.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except Exception:
        try:
            dt = datetime.strptime(s, "%Y-%m-%dT%H:%M:%S%z")
        except Exception:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def load_datetimes_utc(path: Path):
    """
    Read the Takeout JSON and return a list of UTC datetimes according to filters:
    - Only video plays (and optionally Shorts).
    - Exclude Google Ads entries.
    """
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    dts = []
    for item in data:
        t = item.get("time")
        if not t:
            continue
        dt = parse_time_iso8601_utc(t)
        if not dt:
            continue

        url = (item.get("titleUrl") or "")
        if ONLY_VIDEO_WATCHES:
            if INCLUDE_SHORTS:
                is_video = ("youtube.com/watch" in url) or ("youtube.com/shorts" in url)
            else:
                is_video = ("youtube.com/watch" in url)
            if not is_video:
                continue

        if EXCLUDE_GOOGLE_ADS:
            details = item.get("details") or []
            names = [d.get("name", "").lower() for d in details]
            if any(("google ads" in n) or ("anuncis de google" in n) for n in names):
                continue

        dts.append(dt)
    return dts


def build_daily_hour_counts(dts):
    """
    Build a dates × [0..23] DataFrame with counts of plays per day and hour (UTC).
    """
    daily_hour = defaultdict(Counter)  # {date: Counter({hour: count})}
    for dt in dts:
        daily_hour[dt.date()][dt.hour] += 1

    dates = sorted(daily_hour.keys())
    hours = list(range(24))
    rows = [[daily_hour[d].get(h, 0) for h in hours] for d in dates]
    df = pd.DataFrame(rows, index=pd.Index(dates, name="date"), columns=hours)
    return df


def compute_hourly_stats(df: pd.DataFrame) -> pd.DataFrame:
    """
    Given dates×hours counts, compute mean and std per hour across days.
    """
    mean_per_h = df.mean(axis=0)
    std_per_h = df.std(axis=0, ddof=1)
    stats = pd.DataFrame({"mean": mean_per_h, "std": std_per_h})
    stats.index.name = "hour"
    return stats


def plot_mean_histogram(stats: pd.DataFrame, outfile: str, title_suffix: str = ""):
    """
    Plot a bar chart of mean videos/day per hour (0..23) and a horizontal global mean line.
    """
    hours = np.arange(24)
    means = stats["mean"].values
    global_mean = means.mean()

    plt.figure(figsize=(11, 5))
    plt.bar(hours, means, width=0.8)
    plt.axhline(global_mean, linestyle="--", linewidth=1.5)
    plt.xticks(hours)
    plt.xlabel("Hour of day (0–23) [UTC]")
    plt.ylabel("Mean videos per day")
    ttl = "Mean videos/day per hour (UTC)"
    if title_suffix:
        ttl += f" — {title_suffix}"
    plt.title(ttl)
    plt.tight_layout()
    plt.savefig(outfile, dpi=150)
    plt.close()


# ===================== MAIN =====================

def main():
    # 1) Load all timestamps (UTC) with the chosen filters
    dts = load_datetimes_utc(INPUT_JSON)
    if not dts:
        print("No plays found after applying filters.")
        return

    # 2) Build dates×hours table and reindex to include *all* dates in the span (fill zeros)
    df = build_daily_hour_counts(dts)
    full_range = pd.date_range(df.index.min(), df.index.max(), freq="D").date
    df = df.reindex(full_range).fillna(0).astype(int)
    df.index.name = "date"
    df.to_csv(CSV_COUNTS, encoding="utf-8")
    print(f"[OK] Wrote: {CSV_COUNTS} ({len(df)} days, {df.values.sum()} total plays)")

    # 3) Stats (all days)
    stats_all = compute_hourly_stats(df)
    stats_all.to_csv(CSV_STATS, encoding="utf-8")
    print(f"[OK] Wrote: {CSV_STATS}")
    print("\n== Per-hour summary (videos/day, UTC, ALL DAYS) ==")
    print(stats_all.round(3))

    # 4) Plot single histogram (bars = mean/hour, line = global mean)
    plot_mean_histogram(stats_all, PNG_HIST, title_suffix="All days")
    print(f"[OK] Wrote: {PNG_HIST}")

    # 5) Optional: repeat excluding zero-activity days
    if GENERATE_NOZERO:
        day_totals = df.sum(axis=1)
        nonzero_mask = day_totals > 0
        n_zero = (~nonzero_mask).sum()
        n_nz = nonzero_mask.sum()

        if n_nz > 0:
            df_nz = df.loc[nonzero_mask]
            stats_nz = compute_hourly_stats(df_nz)
            stats_nz.to_csv(CSV_STATS_NOZERO, encoding="utf-8")
            plot_mean_histogram(stats_nz, PNG_HIST_NOZERO, title_suffix="No zero-activity days")

            print(f"\n[Info] Zero-activity days excluded: {n_zero} (kept {n_nz} active days).")
            print("[OK] Wrote:", CSV_STATS_NOZERO)
            print("[OK] Wrote:", PNG_HIST_NOZERO)
            print("\n== Per-hour summary (videos/day, UTC, NO ZERO DAYS) ==")
            print(stats_nz.round(3))
        else:
            print("\n[Info] No zero-activity days to exclude; skipping 'nozero' outputs.")

    # 6) Quick diagnostics
    top3 = stats_all["mean"].sort_values(ascending=False).head(3)
    print("\nTop-3 hours by mean (videos/day):")
    for h, m in top3.items():
        print(f"  Hour {int(h):02d}: {m:.3f}")
    print(f"Date span: {df.index.min()} → {df.index.max()}  (days: {len(df)})")


if __name__ == "__main__":
    main()
