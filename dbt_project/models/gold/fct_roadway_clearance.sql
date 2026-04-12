{{ config(materialized='table') }}

WITH gridded AS (
    SELECT
        floor(x / {{ var('grid_size_m', 0.5) }}) * {{ var('grid_size_m', 0.5) }} AS grid_x,
        floor(y / {{ var('grid_size_m', 0.5) }}) * {{ var('grid_size_m', 0.5) }} AS grid_y,
        elevation_local,
        elevation_global,
        intensity
    FROM {{ ref('stg_lidar_points') }}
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