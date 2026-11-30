"""Utility functions for the Mapillary Downloader."""

import re

_NUM = re.compile(r"[-+]?\d+(?:\.\d+)?")


def parse_latlon(text: str) -> tuple[float, float]:
    """Parse a point copied from a map, e.g. '23.810331, 90.412521'.

    Returns (lat, lon). If the first number can't be a latitude
    (|value| > 90), the pair is assumed to be 'lon, lat' and swapped.
    """
    nums = [float(n) for n in _NUM.findall(text)]
    if len(nums) != 2:
        raise ValueError(f"Could not read a lat,lon pair from: {text!r}")

    a, b = nums
    lat, lon = (b, a) if abs(a) > 90 and abs(b) <= 90 else (a, b)

    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError(f"Coordinates out of range: lat={lat}, lon={lon}")
    return lat, lon


def bbox_from_corners(p1: str, p2: str) -> str:
    """Build 'min_lon,min_lat,max_lon,max_lat' from any two opposite corners."""
    lat1, lon1 = parse_latlon(p1)
    lat2, lon2 = parse_latlon(p2)

    min_lon, max_lon = sorted((lon1, lon2))
    min_lat, max_lat = sorted((lat1, lat2))

    if min_lon == max_lon or min_lat == max_lat:
        raise ValueError("The two points form a line, not a rectangle.")

    return f"{min_lon},{min_lat},{max_lon},{max_lat}"


def bbox_from_text(text: str) -> str:
    """Build a bbox from any text holding two lat,lon points (4 numbers total)."""
    nums = _NUM.findall(text)
    if len(nums) != 4:
        raise ValueError(
            f"Expected 2 points (4 numbers: lat, lon, lat, lon), found {len(nums)}"
        )
    return bbox_from_corners(f"{nums[0]},{nums[1]}", f"{nums[2]},{nums[3]}")


def normalize_bbox(bbox: str) -> str:
    """Take any two opposite corners as 'lon,lat,lon,lat' and return a valid bbox."""
    nums = [float(n) for n in _NUM.findall(bbox)]
    if len(nums) != 4:
        raise ValueError(f"Bbox needs 4 numbers, got: {bbox!r}")
    lon1, lat1, lon2, lat2 = nums
    return f"{min(lon1, lon2)},{min(lat1, lat2)},{max(lon1, lon2)},{max(lat1, lat2)}"
