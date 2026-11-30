"""Reads grid bounding boxes from an input file and runs the download script for each.

Input file format (one grid per line):
ID,min_lon,min_lat,max_lon,max_lat

Example:
    grid1,-122.5,37.7,-122.4,37.8

Uses the MAPILLARY_TOKEN environment variable and saves data under ./downloads.
"""
import subprocess
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configuration
INPUT_FILE = "downloads/study_area_segments.txt"
TOKEN = os.environ.get("MAPILLARY_TOKEN")
BASE_OUTPUT_DIR = "./downloads"


def run_batch_download():
    if not TOKEN:
        print("Error: MAPILLARY_TOKEN is not set.")
        return
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found.")
        return

    with open(INPUT_FILE, "r") as f:
        for line in f:
            if not line.strip():
                continue

            grid_id, min_lon, min_lat, max_lon, max_lat = [
                p.strip() for p in line.strip().split(",")
            ]
            output_path = os.path.join(BASE_OUTPUT_DIR, grid_id)

            command = [
                "python3", "scripts/download_bbox.py",
                "--token", TOKEN,
                "--corners", f"{min_lat},{min_lon}", f"{max_lat},{max_lon}",
                "--output", output_path,
                "--limit", "1000",
            ]

            print(f"----- Processing Grid {grid_id} -----")
            try:
                subprocess.run(command, check=True)
            except subprocess.CalledProcessError as e:
                print(f"Failed to download grid {grid_id}: {e}")


if __name__ == "__main__":
    run_batch_download()