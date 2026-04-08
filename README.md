# Groundwater Level Trend Analysis — India (1994-2024)

A data-driven analysis of groundwater depletion trends across India using 30 years of monitoring data from the **Central Ground Water Board (CGWB)**.

The pipeline extracts data from CGWB PDF reports, cleans and merges it into a unified dataset (~1.5 million records, ~38,000 monitoring stations), runs OLS regression per station, and produces publication-ready visualisations and interactive maps.

---

## Key Findings (Pre-Monsoon Season)

| Metric | Value |
|---|---|
| Stations analysed | 26,294 |
| Declining (slope > +0.10 m/yr) | 27.0 % |
| Stable (slope +/-0.10 m/yr) | 48.0 % |
| Recovering (slope < -0.10 m/yr) | 25.0 % |

**Top declining states:** Punjab (65.9 %), Haryana (58.8 %), Delhi (56.6 %), Rajasthan (44.4 %)

---

## Repository Structure

```
├── 01_extract_pdf.py          # Step 1: Extract tables from CGWB PDF reports
├── 02_merge_clean.py          # Step 2: Merge & clean all season CSVs
├── 03_trend_analysis.py       # Step 3: OLS regression per station
├── 04_visualise.py            # Step 4: Generate 8 analytical plots
├── 05_map_declining_zones.py  # Step 5: Static + interactive depletion maps
├── RUN_ALL.py                 # Run steps 2-5 in sequence
├── requirements.txt
│
├── data/
│   ├── raw/                   # Source CGWB PDFs (not tracked — too large)
│   ├── extracted/             # CSVs extracted from PDFs (not tracked)
│   ├── processed/             # master_groundwater.csv (not tracked — 156 MB)
│   └── results/               # Summary CSVs (all tracked)
│
└── outputs/
    ├── plots/                 # 8 PNG charts (tracked)
    └── maps/                  # Static PNG map (tracked); interactive HTML (not tracked — 42 MB)
```

## Setup

```bash
# Clone the repository
git clone https://github.com/liquidsnake007/groundwater-level-trend-analysis.git
cd groundwater-level-trend-analysis

# Create a virtual environment (recommended)
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux

# Install dependencies
pip install -r requirements.txt
```

## Data Source

Download the raw PDF reports from the **CGWB Ground Water Level Monitoring** portal:

> <https://cgwb.gov.in/en/ground-water-level-monitoring>

Place the downloaded PDFs in `data/raw/` before running the pipeline. The expected files are:

| Season | PDF filename |
|---|---|
| Pre-Monsoon 1994-2003 | `pre-monsoon_1994-2003.pdf` |
| Pre-Monsoon 2004-2013 | `pre-monsoon_2004-2013.pdf` |
| Pre-Monsoon 2014-2024 | `pre-monsoon_2014-2024.pdf` |
| Post-Monsoon 1994-2023 | `post-monsoon_wl_1994-2023.pdf` |
| Monsoon 1994-2023 | `august_wl_1994-2023.pdf` |
| Winter 1994-2024 | `january_wl_1994-2024.pdf` |

## Running the Pipeline

### Full pipeline (Steps 2-5)

If CSVs are already extracted into `data/extracted/`:

```bash
python RUN_ALL.py
```

### Step by step

```bash
# Step 1 — Extract PDFs (run once per PDF)
python 01_extract_pdf.py --input "data/raw/pre-monsoon_1994-2003.pdf" --output "data/extracted/pre_monsoon_1994_2003.csv" --season pre_monsoon

# Step 2 — Merge & clean
python 02_merge_clean.py

# Step 3 — Trend analysis
python 03_trend_analysis.py

# Step 4 — Visualisations
python 04_visualise.py

# Step 5 — Maps
python 05_map_declining_zones.py
```

## Streamlit Dashboard

After generating outputs (or using the tracked sample outputs), launch the dashboard:

```bash
streamlit run streamlit_app.py
```

The app reads:

- `data/results/*.csv`
- `outputs/plots/*.png`
- `outputs/maps/static_depletion_map.png`
- `outputs/maps/interactive_depletion_map.html`

## Outputs

### Result CSVs (`data/results/`)

| File | Description |
|---|---|
| `station_trends.csv` | Per-station OLS slope, p-value, R-squared, classification |
| `district_summary.csv` | District-level % declining / stable / recovering |
| `state_summary.csv` | State-level aggregation |
| `seasonal_national_avg.csv` | National average DTWL by season and year |

### Plots (`outputs/plots/`)

| # | Plot |
|---|---|
| 01 | National trend by season |
| 02 | Pre-monsoon 30-year trend line |
| 03 | Top 20 declining states (bar chart) |
| 04 | Classification donut chart |
| 05 | Seasonal cycle by decade |
| 06 | Recharge vs depletion scatter |
| 07 | OLS slope distribution histogram |
| 08 | Top 15 declining districts |

### Maps (`outputs/maps/`)

- **static_depletion_map.png** — colour-coded station map of India
- **interactive_depletion_map.html** — Folium/Leaflet map with click-to-inspect popups (42 MB, not tracked in Git)

## Methodology

- **Regression:** Ordinary Least-Squares (OLS) linear regression of Depth-to-Water-Level (DTWL, metres below ground level) against year for each station.
- **Classification thresholds:**
  - *Declining*: slope > +0.10 m/yr (water table falling)
  - *Stable*: slope between -0.10 and +0.10 m/yr
  - *Recovering*: slope < -0.10 m/yr (water table rising)
- **Filters:** States require >= 10 stations; districts require >= 5 stations to appear in rankings.

## License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.

## Author

**Piyush Sahoo** — [github.com/liquidsnake007](https://github.com/liquidsnake007)

## Acknowledgements

- **Central Ground Water Board (CGWB), Ministry of Jal Shakti, Government of India** for making groundwater monitoring data publicly available.
