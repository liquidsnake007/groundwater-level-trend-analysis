"""
RUN_ALL.py — Run the complete groundwater analysis pipeline
===========================================================
This script runs all 5 steps in sequence.

Before running:
1. Place all your extracted CSV files in ./data/extracted/
   (OR run step 1 manually for each PDF first)
2. Install requirements:
   pip install pdfplumber pandas numpy scipy matplotlib folium -q

Then simply:
    python RUN_ALL.py
"""

import subprocess
import sys
from pathlib import Path

STEPS = [
    # (script,          description)
    # Step 1 is run manually per-PDF — see instructions below
    ('02_merge_clean.py',       'Merge & clean all season CSVs'),
    ('03_trend_analysis.py',    'Compute per-station depletion trends'),
    ('04_visualise.py',         'Generate all plots'),
    ('05_map_declining_zones.py','Create geographic maps'),
]


def run_step(script: str, desc: str):
    print(f"\n{'═'*60}")
    print(f"  ▶  {desc}")
    print(f"     {script}")
    print('═'*60)
    result = subprocess.run([sys.executable, script], capture_output=False)
    if result.returncode != 0:
        print(f"\n❌  Step failed: {script}")
        sys.exit(1)


if __name__ == '__main__':
    print("""
╔══════════════════════════════════════════════════════════╗
║     GROUNDWATER LEVEL TREND ANALYSIS — FULL PIPELINE    ║
╚══════════════════════════════════════════════════════════╝

STEP 0: Extract PDFs to CSV (run once per PDF file)
──────────────────────────────────────────────────
Run these commands for each of your 6 PDF files:

  python 01_extract_pdf.py \\
      --input  "data/raw/pre_monsoon_2014_2024.pdf" \\
      --output "data/extracted/pre_monsoon_2014_2024.csv" \\
      --season pre_monsoon

  python 01_extract_pdf.py \\
      --input  "data/raw/pre_monsoon_2004_2013.pdf" \\
      --output "data/extracted/pre_monsoon_2004_2013.csv" \\
      --season pre_monsoon

  python 01_extract_pdf.py \\
      --input  "data/raw/pre_monsoon_1994_2003.pdf" \\
      --output "data/extracted/pre_monsoon_1994_2003.csv" \\
      --season pre_monsoon

  python 01_extract_pdf.py \\
      --input  "data/raw/post_monsoon_1994_2023.pdf" \\
      --output "data/extracted/post_monsoon_1994_2023.csv" \\
      --season post_monsoon

  python 01_extract_pdf.py \\
      --input  "data/raw/monsoon_1994_2023.pdf" \\
      --output "data/extracted/monsoon_1994_2023.csv" \\
      --season monsoon

  python 01_extract_pdf.py \\
      --input  "data/raw/winter_1994_2024.pdf" \\
      --output "data/extracted/winter_1994_2024.csv" \\
      --season winter

After running all extractions, press Enter to continue...
""")

    input()   # Wait for user to confirm PDFs are extracted

    for script, desc in STEPS:
        run_step(script, desc)

    print("""
╔══════════════════════════════════════════════════════════╗
║                  PIPELINE COMPLETE ✅                    ║
╚══════════════════════════════════════════════════════════╝

Results saved to:
  📊  ./data/results/
      station_trends.csv        — per-station OLS results
      district_summary.csv      — district risk classification
      state_summary.csv         — state-level summary
      seasonal_national_avg.csv — national averages by year

  🖼️  ./outputs/plots/
      01_national_trend_by_season.png
      02_pre_monsoon_30yr_trend.png
      03_top20_declining_states.png
      04_classification_donut.png
      05_seasonal_cycle_by_decade.png
      06_recharge_vs_depletion.png
      07_slope_distribution.png
      08_top15_districts.png

  🗺️  ./outputs/maps/
      interactive_depletion_map.html   ← open in browser
      static_depletion_map.png
""")
