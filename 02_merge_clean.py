"""
STEP 2 — Merge & Clean All Datasets
=====================================
Combines all 6 extracted CSV files into one master dataset,
handles duplicates, standardises column types, and saves
a clean master CSV ready for analysis.

Usage:
    python 02_merge_clean.py

Expected input files in ./data/extracted/:
    pre_monsoon_1994_2003.csv
    pre_monsoon_2004_2013.csv
    pre_monsoon_2014_2024.csv
    post_monsoon_1994_2023.csv
    monsoon_1994_2023.csv
    winter_1994_2024.csv
"""

import pandas as pd
import numpy as np
from pathlib import Path

# ── Config ────────────────────────────────────────────────────────────────
INPUT_DIR  = Path('./data/extracted')
OUTPUT_DIR = Path('./data/processed')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DATASETS = {
    # filename                         season          period
    'pre_monsoon_1994_2003.csv'   : ('pre_monsoon',   '1994–2003'),
    'pre_monsoon_2004_2013.csv'   : ('pre_monsoon',   '2004–2013'),
    'pre_monsoon_2014_2024.csv'   : ('pre_monsoon',   '2014–2024'),
    'post_monsoon_1994_2023.csv'  : ('post_monsoon',  '1994–2023'),
    'monsoon_1994_2023.csv'       : ('monsoon',       '1994–2023'),
    'winter_1994_2024.csv'        : ('winter',        '1994–2024'),
}


def load_and_validate(path: Path, season: str) -> pd.DataFrame:
    """Load a CSV and apply basic validation."""
    df = pd.read_csv(path, parse_dates=['date'])
    df['season'] = season   # ensure season label is correct

    # Type coercion
    df['lat']   = pd.to_numeric(df['lat'],   errors='coerce')
    df['lon']   = pd.to_numeric(df['lon'],   errors='coerce')
    df['dtwl']  = pd.to_numeric(df['dtwl'],  errors='coerce')
    df['year']  = pd.to_numeric(df['year'],  errors='coerce').astype('Int64')
    df['month'] = pd.to_numeric(df['month'], errors='coerce').astype('Int64')

    before = len(df)
    # Drop rows with missing core values
    df.dropna(subset=['lat', 'lon', 'dtwl', 'date'], inplace=True)
    # Remove physically implausible DTWL values
    df = df[(df['dtwl'] >= 0) & (df['dtwl'] <= 150)]
    after = len(df)

    if before != after:
        print(f"     Dropped {before - after:,} invalid rows")
    return df


def merge_all() -> pd.DataFrame:
    frames = []
    print("\n  Loading datasets …")
    for filename, (season, period) in DATASETS.items():
        path = INPUT_DIR / filename
        if not path.exists():
            print(f"     SKIPPED (not found): {filename}")
            continue
        df = load_and_validate(path, season)
        print(f"     {filename:<40}  {len(df):>8,} rows  ({period})")
        frames.append(df)

    if not frames:
        raise FileNotFoundError(
            "No CSV files found in ./data/extracted/\n"
            "Run 01_extract_pdf.py first to generate the CSVs."
        )

    master = pd.concat(frames, ignore_index=True)

    # ── Deduplication ────────────────────────────────────────────────────
    # Same station, same season, same year → keep mean DTWL
    dup_key = ['station_id', 'season', 'year']
    before  = len(master)
    master  = (master
               .groupby(dup_key, as_index=False)
               .agg({
                   'state'   : 'first',
                   'district': 'first',
                   'block'   : 'first',
                   'village' : 'first',
                   'lat'     : 'first',
                   'lon'     : 'first',
                   'date'    : 'first',
                   'month'   : 'first',
                   'dtwl'    : 'mean',
               }))
    after = len(master)
    if before != after:
        print(f"\n     Collapsed {before - after:,} duplicates → {after:,} unique station-season-year rows")

    master.sort_values(['station_id', 'season', 'year'], inplace=True)
    master.reset_index(drop=True, inplace=True)

    return master


def print_summary(df: pd.DataFrame):
    print("\n" + "═"*55)
    print("  MASTER DATASET SUMMARY")
    print("═"*55)
    print(f"  Total rows         : {len(df):,}")
    print(f"  Unique stations    : {df['station_id'].nunique():,}")
    print(f"  States covered     : {df['state'].nunique()}")
    print(f"  Year range         : {df['year'].min()} – {df['year'].max()}")
    print(f"\n  Rows by season:")
    for season, grp in df.groupby('season'):
        print(f"    {season:<18}: {len(grp):>8,}  |  "
              f"years {grp['year'].min()}–{grp['year'].max()}")
    print(f"\n  DTWL statistics (mbgl):")
    print(f"    Min    : {df['dtwl'].min():.2f}")
    print(f"    Median : {df['dtwl'].median():.2f}")
    print(f"    Mean   : {df['dtwl'].mean():.2f}")
    print(f"    Max    : {df['dtwl'].max():.2f}")
    print("═"*55)


if __name__ == '__main__':
    master = merge_all()
    print_summary(master)

    out_path = OUTPUT_DIR / 'master_groundwater.csv'
    master.to_csv(out_path, index=False)
    print(f"\n  Master dataset saved → {out_path}")
    print(f"    Shape: {master.shape[0]:,} rows × {master.shape[1]} columns\n")
