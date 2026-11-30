# API Documentation: Mapillary Image Downloader

Technical reference for the `mapillary_downloader` package, which retrieves street-level imagery and metadata through the [Mapillary API v4](https://www.mapillary.com/developer/api-documentation).

**Release version:** 0.1.0 · **Python:** 3.10+

---

## Contents

1. [Installation](#installation)
2. [Authentication](#authentication)
3. [Coordinate handling](#coordinate-handling)
4. [`MapillaryDownloader`](#mapillarydownloader)
5. [Utility functions](#utility-functions)
6. [Command-line interface](#command-line-interface)
7. [Batch downloads](#batch-downloads)
8. [Output format](#output-format)
9. [Constraints and known limitations](#constraints-and-known-limitations)
10. [Error reference](#error-reference)

---

## Installation

For the CLI or development, clone the repository and install it in editable mode:

```bash
git clone https://github.com/ansarker/mapillary-downloader.git
cd mapillary-downloader
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

To use only the Python package:

```bash
pip install git+https://github.com/ansarker/mapillary_downloader.git
```

Dependencies: `requests`, `typing-extensions`, `python-dotenv`.

---

## Authentication

Every request needs a Mapillary access token from the [developer dashboard](https://www.mapillary.com/dashboard/developers). Keep it in a `.env` file in the project root:

```
MAPILLARY_TOKEN=MLY|your_token_here
```

```python
import os
from dotenv import load_dotenv
from mapillary_downloader.downloader import MapillaryDownloader

load_dotenv()
downloader = MapillaryDownloader(os.environ["MAPILLARY_TOKEN"])
```

Security notes:

- Add `.env` to `.gitignore`.
- Quote the token in shell commands, since `|` is a pipe operator.
- An empty token is not rejected locally by the API wrapper, and Mapillary may answer with a `500` rather than an auth error. Check the token if the request URL ends in `access_token=`.
- If a token is exposed, revoke it and create a new one.

---

## Coordinate handling

Mapillary's API expects a bounding box ordered **longitude first**:

```
min_lon,min_lat,max_lon,max_lat
```

Map applications such as the Mapillary website give points as **latitude first** (`lat, lon`). The package bridges the two:

| Input form | Where it is accepted | Notes |
|---|---|---|
| Two `lat, lon` points copied from the map | CLI `--corners`, `bbox_from_text()`, `bbox_from_corners()` | Any two opposite corners, any order. |
| `lon,lat,lon,lat` (any two opposite corners) | `MapillaryDownloader.get_images_in_bbox()` via `normalize_bbox()` | The min and max of each axis are computed for you. |

A bounding box is always rebuilt from the minimum and maximum of each axis, so you never need to order the values yourself.

Swap detection: if a pasted point has a first number above 90 and a second number within ±90, it is read as `lon, lat` and swapped. This cannot detect swaps where both numbers are valid latitudes, so paste points as `lat, lon` as the map provides them.

---

## `MapillaryDownloader`

```python
from mapillary_downloader.downloader import MapillaryDownloader
```

### `MapillaryDownloader(access_token: str)`

Creates a client with a persistent `requests.Session`.

| Parameter | Type | Description |
|---|---|---|
| `access_token` | `str` | Mapillary access token. |

Attributes: `BASE_API_URL = "https://graph.mapillary.com"`, `access_token`, `session`.

### `get_images_in_bbox(bbox, username=None, limit=2000) -> list[str]`

Returns image IDs inside a bounding box, optionally restricted to one contributor.

| Parameter | Type | Default | Description |
|---|---|---|---|
| `bbox` | `str` | required | Two opposite corners as `lon,lat,lon,lat`. Normalized internally. |
| `username` | `str \| None` | `None` | Keep only images whose creator username matches (case-insensitive). |
| `limit` | `int` | `2000` | Maximum number of IDs to return, applied after filtering. |

Behavior:

- Sends one request to the `images` endpoint with `bbox`, `fields` and `limit=2000`.
- When `username` is set, it also requests the `creator` field and filters the results in Python.
- Returns at most `limit` IDs. It does **not** paginate, so it never returns more than one API response holds.

Raises `ValueError` if `bbox` does not contain exactly four numbers, and `requests.HTTPError` if the API call fails.

```python
ids = downloader.get_images_in_bbox(
    "90.419135,23.769444,90.432567,23.800458",
    username="some_user",
    limit=500,
)
```

### `download_image(image_id, output_dir=".") -> None`

Downloads one image and writes its metadata.

| Parameter | Type | Default | Description |
|---|---|---|---|
| `image_id` | `str` | required | Mapillary image ID. |
| `output_dir` | `str` | `"."` | Base directory. `images/` and `jsons/` are created inside it. |

Steps:

1. Creates `<output_dir>/images` and `<output_dir>/jsons` if missing.
2. Requests the image metadata fields: `thumb_original_url`, `computed_geometry`, `captured_at`, `computed_compass_angle`, `camera_parameters`, `computed_rotation`, `camera_type`.
3. Downloads the original-resolution image from `thumb_original_url`.
4. Writes `<image_id>.jpg` and `<image_id>.json`.

Raises `ValueError` if the response has no `thumb_original_url`, and `requests.HTTPError` if the metadata request fails. Existing files with the same ID are overwritten.

### `_make_api_request(endpoint, params=None) -> dict`

Internal helper. Builds `https://graph.mapillary.com/<endpoint>`, adds `access_token` to the parameters, and returns the parsed JSON. Raises `requests.HTTPError` on any non-2xx response.

---

## Utility functions

```python
from mapillary_downloader.utils import (
    parse_latlon, bbox_from_corners, bbox_from_text, normalize_bbox,
)
```

### `parse_latlon(text: str) -> tuple[float, float]`

Reads one point such as `"23.810331, 90.412521"` and returns `(lat, lon)`. Tolerates parentheses, extra spaces, or a space instead of a comma. Applies the swap detection described above.

Raises `ValueError` if the text does not contain exactly two numbers or the values are out of range (`|lat| > 90` or `|lon| > 180`).

### `bbox_from_corners(p1: str, p2: str) -> str`

Takes two `lat, lon` strings and returns `"min_lon,min_lat,max_lon,max_lat"`. Raises `ValueError` if the points share a latitude or a longitude (a line, not a rectangle).

### `bbox_from_text(text: str) -> str`

Takes any text holding two points (four numbers in the order `lat, lon, lat, lon`) and returns the bounding box string. This is what the CLI uses for `--corners`.

```python
bbox = bbox_from_text("23.800458, 90.419135, 23.769444, 90.432567")
# "90.419135,23.769444,90.432567,23.800458"
```

Raises `ValueError` unless exactly four numbers are found.

### `normalize_bbox(bbox: str) -> str`

Takes any two opposite corners as `lon,lat,lon,lat` and returns `"min_lon,min_lat,max_lon,max_lat"`. Called internally by `get_images_in_bbox()`. Raises `ValueError` unless exactly four numbers are found.

---

## Command-line interface

Entry point: `mapillary-download` (defined in `setup.py` as `scripts.download_bbox:main`).

```bash
mapillary-download \
    --token "$MAPILLARY_TOKEN" \
    --corners "23.800458, 90.419135" "23.769444, 90.432567" \
    --username some_user \
    --output ./downloads/area_1 \
    --limit 500
```

| Option | Required | Default | Description |
|---|---|---|---|
| `--token` | yes | n/a | Mapillary access token. An empty value exits with an error. |
| `--corners` | yes | n/a | Two opposite `lat, lon` corners; one or more arguments, four numbers in total. |
| `--username` | no | none | Only download images by this contributor. |
| `--output` | no | `./downloads` | Output directory, created if missing. |
| `--limit` | no | `10000` | Maximum images to download. |

Flow: parse corners into a bounding box, print it, fetch image IDs, then download each image sequentially. Any exception during fetching or downloading stops the run and prints `Error: <message>`.

---

## Batch downloads

`run_downloads.py` downloads a study area split into grid cells.

Input file `downloads/study_area_segments.txt`, one cell per line:

```
ID,min_lon,min_lat,max_lon,max_lat
```

For each line the script runs `scripts/download_bbox.py` with `--corners` set from the cell, `--output downloads/<ID>` and `--limit 1000`. A failing cell is reported and the next one continues. The token is read from `MAPILLARY_TOKEN` in `.env`.

---

## Output format

```
<output_dir>/
├── images/<image_id>.jpg
└── jsons/<image_id>.json
```

| JSON field | Source | Description |
|---|---|---|
| `image_name` | derived | `<image_id>.jpg` |
| `latitude`, `longitude` | `computed_geometry.coordinates` | Position of the image. Falls back to `0, 0` if missing. |
| `captured_at` | `captured_at` | Capture time as returned by Mapillary (milliseconds since epoch). |
| `heading` | `computed_compass_angle` | Compass direction of the camera, in degrees. |
| `camera_parameters` | `camera_parameters` | Intrinsic camera parameters. |
| `camera_type` | `camera_type` | Projection type reported by Mapillary. |
| `computed_rotation` | `computed_rotation` | Estimated camera rotation. |
| `annotations` | local | Empty list for your own labels. |

---

## Constraints and known limitations

- **Coordinate order.** The API requires longitude before latitude. Use `--corners` or `bbox_from_text()` and paste points as `lat, lon`; the package orders them correctly.
- **Per-request cap.** A single request returns a limited number of images and is not paginated by this package. For dense areas, split the search into smaller boxes or use the batch grid.
- **Search area size.** Mapillary rejects very large bounding boxes. Reduce the box if you get an error.
- **Username filtering is local.** Matching happens after the response arrives, so only images in the returned batch can match.
- **Rate limiting.** Excessive concurrent requests may be throttled. Downloads run sequentially.
- **No retries or resume.** Failed requests are not retried, and a re-run overwrites existing files.
- **Disk space.** Original-resolution images are large. Check free space before large runs.

---

## Error reference

| Error | Meaning | Fix |
|---|---|---|
| `500 Server Error` with `access_token=` empty in the URL | No token was passed. | Set `MAPILLARY_TOKEN`; check `.env` is loaded. |
| `401` / `403` | Invalid or revoked token. | Generate a new token. |
| `ValueError: Expected 2 points (4 numbers ...)` | `--corners` did not hold four numbers. | Check quoting and that both points are complete. |
| `ValueError: Coordinates out of range` | Latitude beyond ±90 or longitude beyond ±180. | Check the pasted values. |
| `ValueError: The two points form a line, not a rectangle.` | Both points share a latitude or longitude. | Pick two opposite corners. |
| `ValueError: No image found for ID` | The metadata response had no image URL. | Skip the image; it may have been removed. |
| `Found 0 images` | Empty area, or the username has no images in the returned batch. | Try a tighter box or check the username. |