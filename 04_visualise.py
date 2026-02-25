"""
STEP 4 -- Visualisation
=======================
Generates all charts and plots for the groundwater depletion analysis
using OLS regression results.

Outputs saved to ./outputs/plots/:
    01_national_trend_by_season.png
    02_pre_monsoon_30yr_trend.png
    03_top20_declining_states.png
    04_classification_donut.png
    05_seasonal_cycle_by_decade.png
    06_recharge_vs_depletion.png
    07_slope_distribution.png
    08_top15_districts.png

Usage:
    python 04_visualise.py
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.ticker import MultipleLocator
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# -- Paths ----------------------------------------------------------------
RESULTS_DIR = Path('./data/results')
OUTPUT_DIR  = Path('./outputs/plots')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# -- Style ----------------------------------------------------------------
plt.rcParams.update({
    'figure.facecolor' : '#FAFAFA',
    'axes.facecolor'   : '#FAFAFA',
    'axes.grid'        : True,
    'grid.color'       : '#E0E0E0',
    'grid.linestyle'   : '--',
    'grid.linewidth'   : 0.6,
    'font.family'      : 'DejaVu Sans',
    'axes.spines.top'  : False,
    'axes.spines.right': False,
    'axes.titlesize'   : 13,
    'axes.labelsize'   : 11,
})

SEASON_COLORS = {
    'pre_monsoon' : '#D62728',   # red
    'monsoon'     : '#1F77B4',   # blue
    'post_monsoon': '#2CA02C',   # green
    'winter'      : '#9467BD',   # purple
}
SEASON_LABELS = {
    'pre_monsoon' : 'Pre-Monsoon (Apr–May)',
    'monsoon'     : 'Monsoon (Aug)',
    'post_monsoon': 'Post-Monsoon (Nov)',
    'winter'      : 'Winter (Jan)',
}
CLASS_COLORS = {'Declining': '#D62728', 'Stable': '#FF7F0E', 'Recovering': '#2CA02C'}


def load_data():
    nat    = pd.read_csv(RESULTS_DIR / 'seasonal_national_avg.csv')
    trends = pd.read_csv(RESULTS_DIR / 'station_trends.csv')
    dist   = pd.read_csv(RESULTS_DIR / 'district_summary.csv')
    state  = pd.read_csv(RESULTS_DIR / 'state_summary.csv')
    return nat, trends, dist, state


# -- Plot 1: National average DTWL per season per year --------------------
def plot_national_trend(nat: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(13, 5))

    for season, grp in nat.groupby('season'):
        grp = grp.sort_values('year')
        color = SEASON_COLORS.get(season, 'grey')
        label = SEASON_LABELS.get(season, season)
        ax.plot(grp['year'], grp['mean_dtwl'], color=color,
                linewidth=2.2, marker='o', markersize=4, label=label)
        ax.fill_between(grp['year'],
                        grp['mean_dtwl'] - grp['std_dtwl'],
                        grp['mean_dtwl'] + grp['std_dtwl'],
                        color=color, alpha=0.08)

    ax.set_xlabel('Year')
    ax.set_ylabel('Depth to Water Level (mbgl)')
    ax.set_title('National Average Groundwater Depth by Season (1994–2024)\n'
                 'Higher values = deeper water table = greater depletion',
                 pad=12)
    ax.invert_yaxis()
    ax.legend(loc='lower left', framealpha=0.9)
    ax.xaxis.set_minor_locator(MultipleLocator(1))
    fig.tight_layout()
    path = OUTPUT_DIR / '01_national_trend_by_season.png'
    fig.savefig(path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"  [OK]  Saved: {path.name}")


# -- Plot 2: 30-year pre-monsoon trend with OLS regression line -----------
def plot_premonsoon_30yr(nat: pd.DataFrame):
    pre = nat[nat['season'] == 'pre_monsoon'].sort_values('year')
    if pre.empty:
        print("  >>  No pre-monsoon data for plot 2")
        return

    from scipy.stats import linregress
    slope, intercept, r_value, p_value, _ = linregress(pre['year'], pre['mean_dtwl'])
    trend_y = slope * pre['year'] + intercept

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.bar(pre['year'], pre['mean_dtwl'], color='#D62728', alpha=0.6,
           width=0.7, label='Annual mean DTWL')
    ax.plot(pre['year'], trend_y, color='#7B0000', linewidth=2.5,
            linestyle='--', label=f'OLS trend: {slope:+.3f} m/yr  (R²={r_value**2:.2f}, p={p_value:.3f})')

    ax.set_xlabel('Year')
    ax.set_ylabel('Mean Depth to Water Level (mbgl)')
    ax.set_title('Pre-Monsoon Groundwater Depth -- 30-Year Trend (1994–2024)\n'
                 'OLS linear regression', pad=12)
    ax.legend(framealpha=0.9)
    fig.tight_layout()
    path = OUTPUT_DIR / '02_pre_monsoon_30yr_trend.png'
    fig.savefig(path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"  [OK]  Saved: {path.name}")


# -- Plot 3: Top 20 most declining states ---------------------------------
def plot_top_declining_states(state: pd.DataFrame):
    # Filter: require >=10 stations so tiny states don't mislead
    pre_state = (state[(state['season'] == 'pre_monsoon') & (state['n_stations'] >= 10)]
                 .sort_values('pct_declining', ascending=False)
                 .head(20))
    if pre_state.empty:
        print("  >>  No state data for plot 3")
        return

    fig, ax = plt.subplots(figsize=(11, 7))
    colors = ['#D62728' if p >= 60 else '#FF7F0E' if p >= 30 else '#2CA02C'
              for p in pre_state['pct_declining']]
    bars = ax.barh(pre_state['state'][::-1], pre_state['pct_declining'][::-1],
                   color=colors[::-1], edgecolor='white', linewidth=0.5)

    for bar, val, n in zip(bars, pre_state['pct_declining'][::-1], pre_state['n_stations'][::-1]):
        ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2,
                f'{val:.0f}% (n={n})', va='center', fontsize=9)

    ax.axvline(60, color='#D62728', linestyle='--', linewidth=1, alpha=0.5, label='High Risk (>=60%)')
    ax.axvline(30, color='#FF7F0E', linestyle='--', linewidth=1, alpha=0.5, label='Moderate Risk (>=30%)')
    ax.set_xlabel('% Stations Classified as Declining')
    ax.set_title('Top 20 States by % Declining Groundwater Stations\n(Pre-Monsoon, states with >=10 stations)', pad=12)
    ax.legend(loc='lower right', framealpha=0.9)
    ax.set_xlim(0, 105)
    fig.tight_layout()
    path = OUTPUT_DIR / '03_top20_declining_states.png'
    fig.savefig(path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"  [OK]  Saved: {path.name}")


# -- Plot 4: Classification donut charts (one per season) -----------------
def plot_classification_donuts(trends: pd.DataFrame):
    seasons = trends['season'].unique()
    n = len(seasons)
    if n == 0:
        return

    fig, axes = plt.subplots(1, n, figsize=(4.5 * n, 5))
    if n == 1:
        axes = [axes]

    for ax, season in zip(axes, seasons):
        counts = (trends[trends['season'] == season]['classification']
                  .value_counts()
                  .reindex(['Declining', 'Stable', 'Recovering'], fill_value=0))
        total = counts.sum()
        colors = [CLASS_COLORS[c] for c in counts.index]
        wedges, _ = ax.pie(counts, colors=colors, startangle=90,
                           wedgeprops=dict(width=0.55, edgecolor='white', linewidth=2))
        ax.text(0, 0, f'{total:,}\nstations', ha='center', va='center',
                fontsize=10, fontweight='bold')
        ax.set_title(SEASON_LABELS.get(season, season), pad=8, fontsize=11)

        legend_patches = [mpatches.Patch(color=CLASS_COLORS[c],
                          label=f'{c}: {counts[c]:,} ({counts[c]/total*100:.0f}%)')
                          for c in ['Declining', 'Stable', 'Recovering']]
        ax.legend(handles=legend_patches, loc='lower center',
                  bbox_to_anchor=(0.5, -0.18), fontsize=8.5, framealpha=0.9)

    fig.suptitle('Groundwater Station Classification by Season', y=1.02, fontsize=13)
    fig.tight_layout()
    path = OUTPUT_DIR / '04_classification_donut.png'
    fig.savefig(path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"  [OK]  Saved: {path.name}")


# -- Plot 5: Seasonal cycle -- compare 1990s vs 2010s vs 2020s -------------
def plot_seasonal_cycle_by_decade(nat: pd.DataFrame):
    DECADE_BINS = {
        '1994–2003': (1994, 2003),
        '2004–2013': (2004, 2013),
        '2014–2024': (2014, 2024),
    }
    SEASON_ORDER = ['monsoon', 'post_monsoon', 'winter', 'pre_monsoon']
    SEASON_SHORT = {
        'monsoon': 'Aug\n(Monsoon)',
        'post_monsoon': 'Nov\n(Post-M)',
        'winter': 'Jan\n(Winter)',
        'pre_monsoon': 'Apr\n(Pre-M)',
    }

    available = nat['season'].unique()
    order = [s for s in SEASON_ORDER if s in available]

    season_avgs = (nat.groupby(['season','year'])['mean_dtwl']
                     .mean().reset_index())

    decade_data = {}
    for label, (y1, y2) in DECADE_BINS.items():
        sub = season_avgs[(season_avgs['year'] >= y1) & (season_avgs['year'] <= y2)]
        if not sub.empty:
            decade_data[label] = sub.groupby('season')['mean_dtwl'].mean()

    if not decade_data:
        print("  >>  Insufficient data for seasonal cycle plot")
        return

    fig, ax = plt.subplots(figsize=(9, 5))
    decade_colors = ['#1F77B4', '#FF7F0E', '#D62728']
    x = np.arange(len(order))

    for i, (label, vals) in enumerate(decade_data.items()):
        y = [vals.get(s, np.nan) for s in order]
        ax.plot(x, y, marker='o', markersize=9, linewidth=2.5,
                color=decade_colors[i], label=label)
        for xi, yi in zip(x, y):
            if not np.isnan(yi):
                ax.annotate(f'{yi:.1f}', (xi, yi),
                            textcoords='offset points', xytext=(0, 8),
                            ha='center', fontsize=8.5)

    ax.set_xticks(x)
    ax.set_xticklabels([SEASON_SHORT.get(s, s) for s in order])
    ax.set_ylabel('Mean DTWL (mbgl)')
    ax.set_title('Annual Groundwater Cycle -- Comparison Across Decades\n'
                 'Rising lines across decades = long-term depletion', pad=12)
    ax.legend(title='Decade', framealpha=0.9)
    fig.tight_layout()
    path = OUTPUT_DIR / '05_seasonal_cycle_by_decade.png'
    fig.savefig(path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"  [OK]  Saved: {path.name}")


# -- Plot 6: Recharge vs Depletion gap (Pre-M minus Post-M) ---------------
def plot_recharge_gap(nat: pd.DataFrame):
    pre  = nat[nat['season'] == 'pre_monsoon'].set_index('year')['mean_dtwl']
    post = nat[nat['season'] == 'post_monsoon'].set_index('year')['mean_dtwl']

    common = pre.index.intersection(post.index)
    if len(common) < 3:
        print("  >>  Not enough overlapping years for recharge gap plot")
        return

    gap = (pre.loc[common] - post.loc[common]).sort_index()

    fig, ax = plt.subplots(figsize=(12, 4.5))
    colors = ['#D62728' if g > 0 else '#2CA02C' for g in gap]
    ax.bar(gap.index, gap.values, color=colors, width=0.7, edgecolor='white')
    ax.axhline(0, color='black', linewidth=1)
    ax.axhline(gap.mean(), color='#7B0000', linewidth=1.5,
               linestyle='--', label=f'Mean gap: {gap.mean():.2f} m')

    ax.set_xlabel('Year')
    ax.set_ylabel('DTWL Gap (mbgl)')
    ax.set_title('Pre-Monsoon minus Post-Monsoon DTWL Gap\n'
                 'Positive (red) = aquifer not recovering fully; Negative (green) = good recharge', pad=12)
    ax.legend(framealpha=0.9)
    fig.tight_layout()
    path = OUTPUT_DIR / '06_recharge_vs_depletion.png'
    fig.savefig(path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"  [OK]  Saved: {path.name}")


# -- Plot 7: Slope distribution histogram ---------------------------------
def plot_slope_distribution(trends: pd.DataFrame):
    pre = trends[trends['season'] == 'pre_monsoon']
    if pre.empty:
        return

    fig, ax = plt.subplots(figsize=(10, 4.5))
    slopes = pre['slope_m_yr'].clip(-2, 2)
    ax.hist(slopes, bins=80, color='#D62728', alpha=0.7, edgecolor='white', linewidth=0.3)
    ax.axvline(0, color='black', linewidth=1.5, linestyle='-')
    ax.axvline(slopes.mean(), color='#7B0000', linewidth=2,
               linestyle='--', label=f'Mean slope: {slopes.mean():+.3f} m/yr')
    ax.axvline(0.10,  color='orange', linewidth=1.5,
               linestyle=':', label='Declining threshold (+0.10)')
    ax.axvline(-0.10, color='green', linewidth=1.5,
               linestyle=':', label='Recovering threshold (-0.10)')

    ax.set_xlabel('Trend Slope (m/year)  --  Positive = water table getting deeper')
    ax.set_ylabel('Number of Stations')
    ax.set_title('Distribution of Groundwater Trend Slopes Across All Stations\n(Pre-Monsoon)', pad=12)
    ax.legend(framealpha=0.9)
    fig.tight_layout()
    path = OUTPUT_DIR / '07_slope_distribution.png'
    fig.savefig(path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"  [OK]  Saved: {path.name}")


# -- Plot 8: Top 15 most at-risk districts bar chart ----------------------
def plot_top_districts(dist: pd.DataFrame):
    # Filter: require >=5 stations so small districts don't dominate with 100%
    pre_dist = (dist[(dist['season'] == 'pre_monsoon') & (dist['n_stations'] >= 5)]
                .sort_values('pct_declining', ascending=False)
                .head(15))
    if pre_dist.empty:
        return

    fig, ax = plt.subplots(figsize=(14, 7))
    colors = ['#D62728' if p >= 60 else '#FF7F0E' for p in pre_dist['pct_declining']]
    labels = [f"{r['district']}\n({r['state'][:12]}, n={r['n_stations']})"
              for _, r in pre_dist.iterrows()]

    bars = ax.barh(range(len(pre_dist)), pre_dist['pct_declining'].values,
                   color=colors, edgecolor='white', linewidth=0.5)
    for bar, val in zip(bars, pre_dist['pct_declining']):
        ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2,
                f'{val:.0f}%', va='center', ha='left', fontsize=9, fontweight='bold')

    ax.set_yticks(range(len(pre_dist)))
    ax.set_yticklabels(labels, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlabel('% Stations Declining')
    ax.set_title('Top 15 Most At-Risk Districts by Groundwater Depletion\n(Pre-Monsoon, districts with >=5 stations)', pad=12)
    ax.axvline(60, color='#D62728', linestyle='--', linewidth=1, alpha=0.6, label='High Risk threshold')
    ax.legend(framealpha=0.9, loc='lower right')
    ax.set_xlim(0, 110)
    fig.tight_layout()
    path = OUTPUT_DIR / '08_top15_districts.png'
    fig.savefig(path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"  [OK]  Saved: {path.name}")


if __name__ == '__main__':
    print("[04]  Loading results ...")
    nat, trends, dist, state = load_data()

    print("\n  Generating plots ...")
    plot_national_trend(nat)
    plot_premonsoon_30yr(nat)
    plot_top_declining_states(state)
    plot_classification_donuts(trends)
    plot_seasonal_cycle_by_decade(nat)
    plot_recharge_gap(nat)
    plot_slope_distribution(trends)
    plot_top_districts(dist)

    print(f"\n[OK]  All plots saved to: {OUTPUT_DIR}\n")
