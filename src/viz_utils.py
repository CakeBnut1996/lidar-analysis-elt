import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import LineString

def plot_lidar_2d(lidar_table, ax=None, color_by='intensity', title="LiDAR Top-Down View"):
    """
    Plots a 2D bird's-eye view of a LiDAR sweep.
    """
    df = lidar_table.to_pandas()
    
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 10))
    
    # Filter points to a 50m radius for better visibility
    mask = (np.abs(df['x']) < 50) & (np.abs(df['y']) < 50)
    df_filtered = df[mask]

    scatter = ax.scatter(
        df_filtered['x'], 
        df_filtered['y'], 
        c=df_filtered[color_by], 
        s=0.1, 
        cmap='viridis'
    )
    
    ax.set_aspect('equal')
    ax.set_title(title)
    ax.set_xlabel("X (meters)")
    ax.set_ylabel("Y (meters)")
    ax.grid(True, linestyle='--', alpha=0.5)
    return ax

def reconstruct_centerlines(map_data):
    """
    Revised Transformation: Handles boundary points stored as 
    lists of dictionaries [{'x':..., 'y':..., 'z':...}].
    """
    lanes = []
    segments = map_data.get("lane_segments", {})

    for lane_id, seg in segments.items():
        left = seg.get("left_lane_boundary", [])
        right = seg.get("right_lane_boundary", [])

        if len(left) > 0 and len(right) > 0:
            # 1. Convert list of dicts to 2D numpy arrays [[x, y, z], ...]
            try:
                l_pts = np.array([[p['x'], p['y'], p['z']] for p in left])
                r_pts = np.array([[p['x'], p['y'], p['z']] for p in right])
            except (KeyError, TypeError):
                # Fallback if some points are already lists or missing keys
                l_pts = np.array(left)
                r_pts = np.array(right)

            # 2. Match lengths by truncating to the shorter boundary
            min_len = min(len(l_pts), len(r_pts))
            
            # 3. Calculate Midpoints: (Left + Right) / 2
            # This now works because l_pts and r_pts are pure numeric arrays
            center_pts = (l_pts[:min_len] + r_pts[:min_len]) / 2.0

            # 4. Create the LineString for GIS (using X and Y)
            line = LineString([(p[0], p[1]) for p in center_pts])
            
            lanes.append({
                "lane_id": lane_id,
                "lane_type": seg.get("lane_type"),
                "is_intersection": seg.get("is_intersection"),
                "geometry": line
            })

    if not lanes:
        print("Warning: No valid boundaries found to reconstruct centerlines.")
        return None

    return gpd.GeoDataFrame(lanes)