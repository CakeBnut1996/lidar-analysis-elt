import duckdb
import os
import pyarrow.feather as feather
import s3fs
from dotenv import load_dotenv

load_dotenv()

def get_md_connection():
    load_dotenv()
    token = os.getenv("MOTHERDUCK_TOKEN")
    return duckdb.connect("md:", config={"motherduck_token": token})
    

def setup_s3_access(con):
    """Configures the MotherDuck session for public S3 access."""
    con.execute("INSTALL httpfs; LOAD httpfs;")
    con.execute("INSTALL spatial; LOAD spatial;")

    con.execute("SET s3_region='us-east-1';")
    # Argoverse 2 is public; no keys needed, but we must explicitly allow unsigned requests
    con.execute("SET s3_access_key_id=''; SET s3_secret_access_key='';")

def _read_s3_feather(s3_path: str):
    """Reads a .feather file from S3 (anonymous) into a PyArrow Table."""
    fs = s3fs.S3FileSystem(anon=True, client_kwargs={"region_name": "us-east-1"})
    path = s3_path.removeprefix("s3://")
    with fs.open(path, "rb") as f:
        return feather.read_table(f)

def list_s3_contents(prefix):
    fs = s3fs.S3FileSystem(anon=True, client_kwargs={"region_name": "us-east-1"})
    # This only looks at the immediate next level (the Log IDs)
    # It doesn't crawl into the /sensors/ or /map/ subfolders.
    print(f"--- Quickly listing Log IDs in: {prefix} ---")
    return fs.ls(prefix, detail=False)[:10]

def get_file_size(s3_path):
    fs = s3fs.S3FileSystem(anon=True, client_kwargs={"region_name": "us-east-1"})
    
    # s3fs prefers paths without the s3:// prefix
    clean_path = s3_path.replace("s3://", "")
    
    # .info() returns a dictionary of metadata (size, type, ETags, etc.)
    file_info = fs.info(clean_path)
    size_bytes = file_info['size']
    
    print(f"File: {s3_path.split('/')[-1]}")
    print(f"Size: {size_bytes / 1024:.2f} KB ({size_bytes / (1024**2):.2f} MB)")
    return size_bytes

def count_files(s3_path):
    """
    Counts files inside a specific S3 prefix (folder).
    Example: s3://argoverse/datasets/av2/lidar/train/LOG_ID/sensors/lidar/
    """
    fs = s3fs.S3FileSystem(anon=True, client_kwargs={"region_name": "us-east-1"})
    
    clean_path = s3_path.replace("s3://", "")
    
    # ls returns a list of all objects with that prefix
    files = fs.ls(clean_path, detail=False)
    
    print(f"Folder: {s3_path.split('/')[-3]}/{s3_path.split('/')[-2]}")
    print(f"Total Files: {len(files)}")
    return len(files)

def preview_remote_feather(con, s3_path, limit=5):
    """Streams the top N rows from a remote .feather file without loading it all."""
    print(f"--- Streaming Preview: {s3_path} ---")
    table = _read_s3_feather(s3_path)
    return con.from_arrow(table).limit(limit).df()