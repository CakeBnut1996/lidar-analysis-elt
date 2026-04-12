{{ config(materialized='table') }}

WITH raw_data AS (
    SELECT * FROM {{ source('lidar', 'bronze_lidar_points') }}
),
transformed AS (
    SELECT
        x,
        y,
        z AS elevation_local,
        z + {{ var('ego_z_offset', 0.0) }} AS elevation_global,
        intensity,
        log_id,
        sweep_path
    FROM raw_data
    WHERE sqrt(x * x + y * y) <= {{ var('radius_m', 50.0) }}
)
SELECT * FROM transformed