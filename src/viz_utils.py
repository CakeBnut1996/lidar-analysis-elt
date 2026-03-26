import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import json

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

def plot_map_boundaries(map_json_path, ax, fs=None):
    """
    Very basic map visualizer: draws lane boundaries from the JSON.
    Note: Requires s3fs if map is on S3.
    """
    if fs:
        with fs.open(map_json_path, 'r') as f:
            map_data = json.load(f)
    else:
        with open(map_json_path, 'r') as f:
            map_data = json.load(f)

    # In AV2, boundaries are often stored under 'static_attributes' or 'lane_segments'
    # This is a simplified extractor for the driveable area/lane edges
    for segment in map_data.get('lane_segments', {}).values():
        for boundary in ['left_lane_boundary', 'right_lane_boundary']:
            pts = np.array(segment[boundary])
            ax.plot(pts[:, 0], pts[:, 1], 'r-', linewidth=0.5, alpha=0.7)
            
    return ax

def visualize_sweep_interactive(lidar_table):
    """
    Creates an interactive 3D plot using Plotly (Great for Notebooks).
    """
    import plotly.express as px
    df = lidar_table.to_pandas().sample(n=10000) # Downsample for performance
    
    fig = px.scatter_3d(
        df, x='x', y='y', z='z',
        color='intensity',
        size_max=1,
        opacity=0.5,
        title="Interactive 3D LiDAR Sweep"
    )
    fig.update_traces(marker=dict(size=1))
    fig.show()