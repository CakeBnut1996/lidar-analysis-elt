from pathlib import Path

import duckdb


def build_silver_lidar_points(
	con: duckdb.DuckDBPyConnection,
	source_table: str = "bronze_lidar_points",
	target_table: str = "silver_lidar_points",
	radius_m: float = 50.0,
	ego_z_offset: float = 0.0,
) -> None:
	con.execute(
		f"""
		CREATE OR REPLACE TABLE {target_table} AS
		SELECT
			x,
			y,
			z AS elevation_local,
			z + ? AS elevation_global,
			intensity,
			log_id,
			sweep_path
		FROM {source_table}
		WHERE sqrt(x * x + y * y) <= ?
		""",
		[ego_z_offset, radius_m],
	)


def build_gold_clearance_grid(
	con: duckdb.DuckDBPyConnection,
	source_table: str = "silver_lidar_points",
	target_table: str = "gold_roadway_clearance",
	grid_size_m: float = 0.5,
) -> None:
	con.execute(
		f"""
		CREATE OR REPLACE TABLE {target_table} AS
		WITH gridded AS (
			SELECT
				floor(x / ?) * ? AS grid_x,
				floor(y / ?) * ? AS grid_y,
				elevation_local,
				elevation_global,
				intensity
			FROM {source_table}
		)
		SELECT
			grid_x,
			grid_y,
			quantile_cont(elevation_global, 0.10) FILTER (WHERE elevation_local < 0.5) AS road_elevation,
			quantile_cont(elevation_global, 0.15) FILTER (WHERE elevation_local > 3.5) AS ceiling_elevation,
			count(*) AS points_in_cell,
			avg(intensity) AS avg_intensity,
			(
				quantile_cont(elevation_global, 0.15) FILTER (WHERE elevation_local > 3.5)
				- quantile_cont(elevation_global, 0.10) FILTER (WHERE elevation_local < 0.5)
			) AS vertical_clearance
		FROM gridded
		GROUP BY 1, 2
		HAVING road_elevation IS NOT NULL AND ceiling_elevation IS NOT NULL
		""",
		[grid_size_m, grid_size_m, grid_size_m, grid_size_m],
	)


def export_gold_outputs(
	con: duckdb.DuckDBPyConnection,
	source_table: str = "gold_roadway_clearance",
	output_dir: str = "outputs",
) -> tuple[str, str]:
	Path(output_dir).mkdir(parents=True, exist_ok=True)
	parquet_path = str(Path(output_dir) / "roadway_clearance.parquet")
	csv_path = str(Path(output_dir) / "roadway_clearance.csv")

	con.execute(f"COPY {source_table} TO '{parquet_path}' (FORMAT PARQUET)")
	con.execute(f"COPY {source_table} TO '{csv_path}' (HEADER, DELIMITER ',')")
	return parquet_path, csv_path
