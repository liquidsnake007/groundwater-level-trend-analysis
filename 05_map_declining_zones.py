"""
STEP 5 -- Geographic Map of Declining Zones
============================================
Creates an interactive HTML map (Folium) and a static PNG map (matplotlib)
showing which stations are Declining / Stable / Recovering.

Classification is based on OLS linear regression slope.

Outputs:
    ./outputs/maps/interactive_depletion_map.html   <- open in browser
    ./outputs/maps/static_depletion_map.png

Usage:
    python 05_map_declining_zones.py

Requirements:
    pip install folium --break-system-packages
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from pathlib import Path

OUTPUT_DIR = Path('./outputs/maps')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CLASS_COLORS = {
    'Declining' : '#D62728',
    'Stable'    : '#FF7F0E',
    'Recovering': '#2CA02C',
}
CLASS_ALPHA = {
    'Declining' : 0.85,
    'Stable'    : 0.35,
    'Recovering': 0.70,
}


def make_static_map(trends: pd.DataFrame, season: str = 'pre_monsoon'):
    pre = trends[(trends['season'] == season)].copy()
    if pre.empty:
        print("  No data for static map")
        return

    fig, ax = plt.subplots(figsize=(13, 10), facecolor='#E8F4F8')
    ax.set_facecolor('#C8DCF0')

    for cls in ['Stable', 'Recovering', 'Declining']:
        sub = pre[pre['classification'] == cls]
        size = 6 if cls == 'Stable' else 10
        ax.scatter(sub['lon'], sub['lat'],
                   c=CLASS_COLORS[cls], s=size,
                   alpha=CLASS_ALPHA[cls], linewidths=0,
                   label=f"{cls} ({len(sub):,} stations)",
                   zorder={'Stable': 1, 'Recovering': 2, 'Declining': 3}[cls])

    ax.set_xlim(68, 98)
    ax.set_ylim(6, 38)
    ax.set_xlabel('Longitude (°E)', fontsize=11)
    ax.set_ylabel('Latitude (°N)', fontsize=11)

    season_label = {
        'pre_monsoon': 'Pre-Monsoon (Apr–May)',
        'post_monsoon': 'Post-Monsoon (Nov)',
        'monsoon': 'Monsoon (Aug)',
        'winter': 'Winter (Jan)',
    }.get(season, season)

    ax.set_title(f'Groundwater Station Classification -- {season_label}\n'
                 f'Red dots = Declining (water table getting deeper year-over-year)',
                 fontsize=13, pad=12)

    legend = ax.legend(loc='lower left', framealpha=0.9, fontsize=10,
                       title='Classification', title_fontsize=10)
    ax.grid(True, alpha=0.3, linewidth=0.5)

    plt.tight_layout()
    path = OUTPUT_DIR / 'static_depletion_map.png'
    fig.savefig(path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"  [OK]  Static map saved -> {path}")


def make_interactive_map(trends: pd.DataFrame, season: str = 'pre_monsoon'):
    try:
        import folium
        from folium.plugins import MarkerCluster
    except ImportError:
        print("  [!]  folium not installed. Run: pip install folium --break-system-packages")
        print("      Skipping interactive map.")
        return

    pre = trends[(trends['season'] == season)].copy()
    if pre.empty:
        print("  No data for interactive map")
        return

    m = folium.Map(
        location=[20.5, 79.0],
        zoom_start=5,
        tiles='CartoDB positron'
    )

    COLOR_MAP = {
        'Declining' : 'red',
        'Stable'    : 'orange',
        'Recovering': 'green',
    }

    cluster = MarkerCluster(
        options={'maxClusterRadius': 30, 'disableClusteringAtZoom': 8}
    ).add_to(m)

    for _, row in pre.iterrows():
        color = COLOR_MAP.get(row['classification'], 'grey')

        popup_html = f"""
        <b>{row.get('village','N/A')}</b><br>
        {row.get('block','')}, {row.get('district','')}<br>
        <b>State:</b> {row['state']}<br>
        <hr>
        <b>Classification:</b> <span style='color:{color}'>{row['classification']}</span><br>
        <b>OLS Slope:</b> {row['slope_m_yr']:+.3f} m/yr<br>
        <b>Mean DTWL:</b> {row['dtwl_mean']:.2f} mbgl<br>
        <b>Total change:</b> {row['total_change_m']:+.2f} m<br>
        <b>Period:</b> {row['year_start']}–{row['year_end']} ({row['n_years']} yrs)<br>
        <b>R²:</b> {row['r_squared']:.3f}  |  <b>p-value:</b> {row['p_value']:.3f}
        """
        folium.CircleMarker(
            location=[row['lat'], row['lon']],
            radius=5 if row['classification'] == 'Declining' else 3,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.7,
            popup=folium.Popup(popup_html, max_width=260),
            tooltip=f"{row['state']} -- {row['classification']} ({row['slope_m_yr']:+.3f} m/yr)"
        ).add_to(cluster)

    # Legend
    legend_html = """
    <div style="position:fixed; bottom:30px; left:30px; z-index:1000;
                background:white; padding:12px 16px; border-radius:8px;
                border:1px solid #ccc; font-size:13px; box-shadow:2px 2px 6px rgba(0,0,0,.2)">
        <b>Groundwater Classification</b><br>
        <small>(OLS Regression Slope)</small><br>
        <span style='color:red'>*</span> Declining (slope &gt;+0.10 m/yr)<br>
        <span style='color:orange'>*</span> Stable (slope +/-0.10 m/yr)<br>
        <span style='color:green'>*</span> Recovering (slope &lt;-0.10 m/yr)
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    path = OUTPUT_DIR / 'interactive_depletion_map.html'
    m.save(str(path))
    print(f"  [OK]  Interactive map saved -> {path}")
    print("      Open this file in your browser for full interactivity!")


if __name__ == '__main__':
    print("[05]   Loading trend data ...")
    trends = pd.read_csv('./data/results/station_trends.csv')
    print(f"    {len(trends):,} station trends loaded")

    for season in ['pre_monsoon', 'post_monsoon', 'winter', 'monsoon']:
        if season in trends['season'].values:
            primary_season = season
            break

    print(f"\n  Using season: {primary_season}")
    make_static_map(trends, primary_season)
    make_interactive_map(trends, primary_season)
    print()
