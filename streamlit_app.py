from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components


BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "data" / "results"
PLOTS_DIR = BASE_DIR / "outputs" / "plots"
MAPS_DIR = BASE_DIR / "outputs" / "maps"


@st.cache_data(show_spinner=False)
def load_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def safe_pct(value: float) -> str:
    if pd.isna(value):
        return "NA"
    return f"{value:.1f}%"


def apply_station_filters(df: pd.DataFrame, seasons: list[str], states: list[str], classes: list[str]) -> pd.DataFrame:
    out = df.copy()
    if seasons:
        out = out[out["season"].isin(seasons)]
    if states:
        out = out[out["state"].isin(states)]
    if classes:
        out = out[out["classification"].isin(classes)]
    return out


def render_missing(path: Path) -> None:
    st.warning(f"Missing file: {path.relative_to(BASE_DIR)}")


def main() -> None:
    st.set_page_config(page_title="Groundwater Trend Dashboard", page_icon="\U0001F4CA", layout="wide")
    st.title("Groundwater Level Trend Dashboard")
    st.caption("Interactive exploration of station trends, state/district risk summaries, and generated project visual outputs.")

    station_path = RESULTS_DIR / "station_trends.csv"
    state_path = RESULTS_DIR / "state_summary.csv"
    district_path = RESULTS_DIR / "district_summary.csv"
    national_path = RESULTS_DIR / "seasonal_national_avg.csv"

    station = load_csv(station_path)
    state = load_csv(state_path)
    district = load_csv(district_path)
    national = load_csv(national_path)

    if station.empty:
        st.error("station_trends.csv is missing or empty. Run the analysis pipeline first.")
        st.stop()

    season_options = sorted(station["season"].dropna().unique().tolist())
    class_options = sorted(station["classification"].dropna().unique().tolist())

    st.sidebar.header("Filters")
    selected_seasons = st.sidebar.multiselect("Season", season_options, default=season_options)

    season_filtered = station[station["season"].isin(selected_seasons)] if selected_seasons else station
    state_options = sorted(season_filtered["state"].dropna().unique().tolist())
    selected_states = st.sidebar.multiselect("State", state_options)
    selected_classes = st.sidebar.multiselect("Classification", class_options, default=class_options)

    filtered_station = apply_station_filters(station, selected_seasons, selected_states, selected_classes)

    st.sidebar.markdown("---")
    st.sidebar.write(f"Rows in view: {len(filtered_station):,}")

    total_stations = len(filtered_station)
    declining_count = int((filtered_station["classification"] == "Declining").sum()) if total_stations else 0
    recovering_count = int((filtered_station["classification"] == "Recovering").sum()) if total_stations else 0
    stable_count = int((filtered_station["classification"] == "Stable").sum()) if total_stations else 0
    significant_count = int(filtered_station["significant"].fillna(False).astype(bool).sum()) if total_stations else 0

    declining_pct = (declining_count / total_stations * 100.0) if total_stations else float("nan")
    significant_pct = (significant_count / total_stations * 100.0) if total_stations else float("nan")
    mean_slope = filtered_station["slope_m_yr"].mean() if total_stations else float("nan")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Stations", f"{total_stations:,}")
    c2.metric("Declining", safe_pct(declining_pct))
    c3.metric("Mean Slope (m/yr)", f"{mean_slope:.3f}" if pd.notna(mean_slope) else "NA")
    c4.metric("Significant Trends", safe_pct(significant_pct))

    tabs = st.tabs(["Overview", "State and District", "Station Explorer", "Maps and Plots"])

    with tabs[0]:
        st.subheader("Classification Mix")
        mix_df = pd.DataFrame(
            {
                "classification": ["Declining", "Stable", "Recovering"],
                "count": [declining_count, stable_count, recovering_count],
            }
        ).set_index("classification")
        st.bar_chart(mix_df)

        st.subheader("National Seasonal Trend")
        if national.empty:
            render_missing(national_path)
        else:
            nat = national.copy()
            if selected_seasons:
                nat = nat[nat["season"].isin(selected_seasons)]
            trend = nat.pivot_table(index="year", columns="season", values="mean_dtwl", aggfunc="mean").sort_index()
            if trend.empty:
                st.info("No national trend data matches current filters.")
            else:
                st.line_chart(trend)

    with tabs[1]:
        st.subheader("Top States by Declining Share")
        if state.empty:
            render_missing(state_path)
        else:
            state_view = state.copy()
            if selected_seasons:
                state_view = state_view[state_view["season"].isin(selected_seasons)]
            if selected_states:
                state_view = state_view[state_view["state"].isin(selected_states)]

            weighted_state = state_view.copy()
            weighted_state["weighted_pct_declining"] = weighted_state["pct_declining"] * weighted_state["n_stations"]
            weighted_state["weighted_mean_slope"] = weighted_state["mean_slope"] * weighted_state["n_stations"]
            grouped_state = (
                weighted_state.groupby("state", as_index=False)
                .agg(
                    n_stations=("n_stations", "sum"),
                    weighted_pct_declining=("weighted_pct_declining", "sum"),
                    weighted_mean_slope=("weighted_mean_slope", "sum"),
                )
            )
            grouped_state["pct_declining"] = grouped_state["weighted_pct_declining"] / grouped_state["n_stations"]
            grouped_state["mean_slope"] = grouped_state["weighted_mean_slope"] / grouped_state["n_stations"]
            grouped_state = grouped_state[["state", "n_stations", "pct_declining", "mean_slope"]].sort_values(
                "pct_declining", ascending=False
            )

            st.dataframe(grouped_state.head(20), width="stretch")

        st.subheader("District Risk Snapshot")
        if district.empty:
            render_missing(district_path)
        else:
            district_view = district.copy()
            if selected_seasons:
                district_view = district_view[district_view["season"].isin(selected_seasons)]
            if selected_states:
                district_view = district_view[district_view["state"].isin(selected_states)]

            district_cols = [
                "state",
                "district",
                "season",
                "n_stations",
                "risk_level",
                "pct_declining",
                "pct_stable",
                "pct_recovering",
                "mean_slope",
            ]
            district_view = district_view.sort_values(["pct_declining", "n_stations"], ascending=[False, False])
            st.dataframe(district_view[district_cols].head(50), width="stretch")

    with tabs[2]:
        st.subheader("Station-Level Data")
        search_station = st.text_input("Search by station_id / district / block / village", value="").strip().lower()

        station_view = filtered_station.copy()
        if search_station:
            mask = (
                station_view["station_id"].astype(str).str.lower().str.contains(search_station)
                | station_view["district"].astype(str).str.lower().str.contains(search_station)
                | station_view["block"].astype(str).str.lower().str.contains(search_station)
                | station_view["village"].astype(str).str.lower().str.contains(search_station)
            )
            station_view = station_view[mask]

        station_cols = [
            "station_id",
            "state",
            "district",
            "block",
            "village",
            "season",
            "n_years",
            "slope_m_yr",
            "p_value",
            "r_squared",
            "classification",
            "significant",
            "lat",
            "lon",
        ]
        st.dataframe(station_view[station_cols], width="stretch", hide_index=True)

        csv_bytes = station_view.to_csv(index=False).encode("utf-8")
        st.download_button("Download filtered station data", data=csv_bytes, file_name="filtered_station_trends.csv", mime="text/csv")

    with tabs[3]:
        st.subheader("Generated Plots")
        plot_files = sorted(PLOTS_DIR.glob("*.png"))
        if not plot_files:
            render_missing(PLOTS_DIR)
        else:
            left, right = st.columns(2)
            for idx, img_path in enumerate(plot_files):
                target = left if idx % 2 == 0 else right
                target.image(str(img_path), caption=img_path.name, width="stretch")

        st.subheader("Maps")
        static_map = MAPS_DIR / "static_depletion_map.png"
        interactive_map = MAPS_DIR / "interactive_depletion_map.html"

        if static_map.exists():
            st.image(str(static_map), caption="Static depletion map", width="stretch")
        else:
            render_missing(static_map)

        if interactive_map.exists():
            with open(interactive_map, "r", encoding="utf-8") as f:
                html_data = f.read()
            components.html(html_data, height=700, scrolling=True)
        else:
            render_missing(interactive_map)


if __name__ == "__main__":
    main()