"""
STEP 3 -- Trend Analysis (OLS Regression)
=========================================
Computes per-station depletion trends using Ordinary Least-Squares (OLS)
linear regression of Depth-to-Water-Level (DTWL) against time.

Classification thresholds:
  - Declining  : OLS slope > +0.10 m/yr  (water table getting deeper)
  - Stable     : OLS slope between +/-0.10 m/yr
  - Recovering : OLS slope < -0.10 m/yr  (water table rising)

Outputs (in ./data/results/):
    station_trends.csv         -- per-station OLS regression results
    district_summary.csv       -- district-level depletion averages
    state_summary.csv          -- state-level summary
    seasonal_national_avg.csv  -- national average DTWL by season & year

Usage:
    python 03_trend_analysis.py
"""

import pandas as pd
import numpy as np
from pathlib import Path
from scipy import stats

# -- Config ----------------------------------------------------------------
INPUT_FILE = Path('./data/processed/master_groundwater.csv')
RESULTS_DIR = Path('./data/results')
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# Classification thresholds (m/year)
DECLINING_THRESH  =  0.10   # slope > +0.10 m/yr  -> Declining (deeper = higher mbgl)
RECOVERING_THRESH = -0.10   # slope < -0.10 m/yr  -> Recovering
# Between these -> Stable

MIN_YEARS = 5   # minimum data points for a reliable trend


def compute_station_trends(df: pd.DataFrame, season: str = 'pre_monsoon') -> pd.DataFrame:
    """
    For each station, run OLS linear regression on DTWL ~ Year.
    Classify as Declining / Stable / Recovering based on slope.
    """
    sub = df[df['season'] == season].copy()
    n_total = sub['station_id'].nunique()
    print(f"\n  Season: {season}  |  {n_total:,} stations")

    results = []
    station_groups = list(sub.groupby('station_id'))
    processed = 0

    for sid, grp in station_groups:
        grp = grp.dropna(subset=['dtwl', 'year']).sort_values('year')
        if len(grp) < MIN_YEARS:
            processed += 1
            continue

        x = grp['year'].astype(float).values
        y = grp['dtwl'].astype(float).values
        span = float(grp['year'].max() - grp['year'].min())

        # -- OLS Regression --------------------------------------------
        slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)

        # -- Classification (based on OLS slope) ----------------------
        if slope > DECLINING_THRESH:
            classification = 'Declining'
        elif slope < RECOVERING_THRESH:
            classification = 'Recovering'
        else:
            classification = 'Stable'

        total_change = slope * span

        results.append({
            'station_id'    : sid,
            'state'         : grp['state'].iloc[0],
            'district'      : grp['district'].iloc[0],
            'block'         : grp['block'].iloc[0],
            'village'       : grp['village'].iloc[0],
            'lat'           : grp['lat'].iloc[0],
            'lon'           : grp['lon'].iloc[0],
            'season'        : season,
            'n_years'       : len(grp),
            'year_start'    : int(float(grp['year'].min())),
            'year_end'      : int(float(grp['year'].max())),
            'dtwl_start'    : round(float(grp.iloc[0]['dtwl']), 3),
            'dtwl_end'      : round(float(grp.iloc[-1]['dtwl']), 3),
            'dtwl_mean'     : round(float(y.mean()), 3),
            'slope_m_yr'    : round(slope, 4),
            'p_value'       : round(p_value, 4),
            'r_squared'     : round(r_value**2, 4),
            'total_change_m': round(total_change, 3),
            'classification': classification,
            'significant'   : p_value < 0.05,
        })

        processed += 1
        if processed % 5000 == 0:
            print(f"     ... {processed:,}/{n_total:,} stations processed")

    print(f"     ... {processed:,}/{n_total:,} done")
    return pd.DataFrame(results)


def district_summary(trends: pd.DataFrame) -> pd.DataFrame:
    """Aggregate trend results to district level."""
    grp = trends.groupby(['state', 'district', 'season'])
    summary = grp.agg(
        n_stations        = ('station_id', 'count'),
        pct_declining     = ('classification', lambda x: (x == 'Declining').mean() * 100),
        pct_stable        = ('classification', lambda x: (x == 'Stable').mean() * 100),
        pct_recovering    = ('classification', lambda x: (x == 'Recovering').mean() * 100),
        mean_slope        = ('slope_m_yr', 'mean'),
        median_dtwl_mean  = ('dtwl_mean', 'median'),
        mean_total_change = ('total_change_m', 'mean'),
    ).reset_index()

    summary['pct_declining']    = summary['pct_declining'].round(1)
    summary['pct_stable']       = summary['pct_stable'].round(1)
    summary['pct_recovering']   = summary['pct_recovering'].round(1)
    summary['mean_slope']       = summary['mean_slope'].round(4)
    summary['mean_total_change'] = summary['mean_total_change'].round(3)

    # Risk label based on % declining
    def risk_label(row):
        if row['pct_declining'] >= 60:   return 'High Risk'
        elif row['pct_declining'] >= 30: return 'Moderate Risk'
        else:                            return 'Low Risk'
    summary['risk_level'] = summary.apply(risk_label, axis=1)
    summary.sort_values('pct_declining', ascending=False, inplace=True)
    return summary


def seasonal_national_avg(df: pd.DataFrame) -> pd.DataFrame:
    """National average DTWL per season per year -- shows macro-level trends."""
    avg = (df.groupby(['season', 'year'])['dtwl']
             .agg(['mean', 'median', 'std', 'count'])
             .reset_index())
    avg.columns = ['season', 'year', 'mean_dtwl', 'median_dtwl', 'std_dtwl', 'n_stations']
    avg = avg.round({'mean_dtwl': 3, 'median_dtwl': 3, 'std_dtwl': 3})
    return avg.sort_values(['season', 'year'])


def print_top_declining(trends: pd.DataFrame, n: int = 10):
    # Deduplicate: keep only the worst (highest slope) station per district
    sig_declining = trends[trends['significant'] & (trends['classification'] == 'Declining')].copy()
    sig_declining = sig_declining.sort_values('slope_m_yr', ascending=False)
    top = (sig_declining
           .drop_duplicates(subset=['state', 'district'], keep='first')
           .head(n))
    print(f"  ** TOP {n} MOST DECLINING DISTRICTS (pre-monsoon, worst station per district, p<0.05):")
    print(f"  {'State':<22} {'District':<18} {'Slope (m/yr)':>12} {'p-value':>8} {'Change':>9} {'Years':>6}")
    print("  " + "-"*78)
    for _, r in top.iterrows():
        print(f"  {r['state'][:21]:<22} {r['district'][:17]:<18} "
              f"{r['slope_m_yr']:>+12.3f} "
              f"{r['p_value']:>8.4f} {r['total_change_m']:>+8.1f}m "
              f"  {r['year_start']}-{r['year_end']}")


if __name__ == '__main__':
    print("[03] Loading master dataset...")
    df = pd.read_csv(INPUT_FILE, parse_dates=['date'])
    print(f"    {len(df):,} rows loaded")

    all_trends = []

    # -- Compute trends for all 4 seasons ---------------------------------
    for season in ['pre_monsoon', 'post_monsoon', 'monsoon', 'winter']:
        if season not in df['season'].values:
            print(f"  >> Season '{season}' not in dataset -- skipping")
            continue
        t = compute_station_trends(df, season)
        all_trends.append(t)
        print(f"     -> {len(t):,} stations with >={MIN_YEARS} years data")

    trends = pd.concat(all_trends, ignore_index=True)

    # -- Classification counts ---------------------------------------------
    print("\n" + "="*60)
    print("  TREND CLASSIFICATION SUMMARY  (OLS Regression)")
    print("="*60)
    for season, grp in trends.groupby('season'):
        total = len(grp)
        sig   = grp['significant'].sum()
        d     = (grp['classification'] == 'Declining').sum()
        s     = (grp['classification'] == 'Stable').sum()
        r     = (grp['classification'] == 'Recovering').sum()
        print(f"\n  {season}")
        print(f"    Stations analysed          : {total:,}")
        print(f"    Significant (p<0.05)       : {sig:,} ({sig/total*100:.0f}%)")
        print(f"    Declining  (slope >+0.10)  : {d:,} ({d/total*100:.0f}%)")
        print(f"    Stable     (slope +/-0.10)   : {s:,} ({s/total*100:.0f}%)")
        print(f"    Recovering (slope <-0.10)  : {r:,} ({r/total*100:.0f}%)")

    # Print top declining for pre-monsoon
    pre_trends = trends[trends['season'] == 'pre_monsoon']
    if not pre_trends.empty:
        print_top_declining(pre_trends)

    # -- Save results ------------------------------------------------------
    trends_path = RESULTS_DIR / 'station_trends.csv'
    trends.to_csv(trends_path, index=False)
    print(f"\n  Saved station trends -> {trends_path}")

    dist_path = RESULTS_DIR / 'district_summary.csv'
    district_summary(trends).to_csv(dist_path, index=False)
    print(f"  Saved district summary -> {dist_path}")

    state_path = RESULTS_DIR / 'state_summary.csv'
    (trends.groupby(['state','season'])
           .agg(n_stations=('station_id','count'),
                pct_declining=('classification', lambda x: round((x=='Declining').mean()*100,1)),
                mean_slope=('slope_m_yr','mean'))
           .reset_index()
           .sort_values('pct_declining', ascending=False)
           .to_csv(state_path, index=False))
    print(f"  Saved state summary -> {state_path}")

    nat_path = RESULTS_DIR / 'seasonal_national_avg.csv'
    seasonal_national_avg(df).to_csv(nat_path, index=False)
    print(f"  Saved national seasonal averages -> {nat_path}\n")
