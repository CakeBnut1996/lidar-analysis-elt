from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="LiDAR Elevation & Clearance", layout="wide")
st.title("Argoverse 2: Roadway Elevation and Vertical Clearance")

parquet_path = Path("outputs/roadway_clearance.parquet")
duckdb_path = Path("data/lidar.duckdb")

if parquet_path.exists():
    clearance_df = pd.read_parquet(parquet_path)
elif duckdb_path.exists():
    con = duckdb.connect(str(duckdb_path))
    clearance_df = con.execute("SELECT * FROM gold_roadway_clearance").df()
    con.close()
else:
    st.error("No output found. Run `python main.py --max-logs 1 --max-sweeps 3` first.")
    st.stop()

if clearance_df.empty:
    st.warning("Gold output is empty. Increase sweep count or adjust clearance thresholds.")
    st.stop()

clearance_min = float(clearance_df["vertical_clearance"].min())
clearance_max = float(clearance_df["vertical_clearance"].max())
selected_range = st.slider(
    "Vertical clearance filter (meters)",
    min_value=clearance_min,
    max_value=clearance_max,
    value=(clearance_min, clearance_max),
)

filtered_df = clearance_df[
    (clearance_df["vertical_clearance"] >= selected_range[0])
    & (clearance_df["vertical_clearance"] <= selected_range[1])
]

col1, col2, col3 = st.columns(3)
col1.metric("Grid Cells", f"{len(filtered_df):,}")
col2.metric("Avg Clearance (m)", f"{filtered_df['vertical_clearance'].mean():.2f}")
col3.metric("Min Clearance (m)", f"{filtered_df['vertical_clearance'].min():.2f}")

fig = px.scatter(
    filtered_df,
    x="grid_x",
    y="grid_y",
    color="vertical_clearance",
    size="points_in_cell",
    color_continuous_scale="Turbo",
    title="Vertical Clearance Heatmap by Grid Cell",
)
fig.update_layout(height=650)
st.plotly_chart(fig, use_container_width=True)

st.subheader("Lowest-Clearance Cells")
st.dataframe(
    filtered_df.sort_values("vertical_clearance", ascending=True).head(25),
    use_container_width=True,
)
