# Mapillary Image Downloader

A Python package and command-line tool for downloading street-level imagery from [Mapillary](https://www.mapillary.com), built for large-scale geospatial research. Give it two corners of a rectangle, exactly as you copy them from the Mapillary map, and it downloads every image inside, along with a JSON metadata file for each one.

## Features

- **Paste coordinates straight from the map.** Right-click a point on Mapillary, copy the `lat, lon`, and paste it. Corner order does not matter; the rectangle is built for you.
- **Optional username filter** to keep only images captured by one contributor.
- **Image + metadata output.** Each image is saved as a `.jpg` with a matching `.json` containing position, heading, capture time and camera parameters.
- **Batch mode** for study areas split into a grid of smaller boxes.
- **Python API** for use inside your own pipeline.

## Requirements

- Python **3.10 or newer**
- A Mapillary access token ([developer dashboard](https://www.mapillary.com/dashboard/developers))

## Installation

```bash
git clone https://github.com/ansarker/mapillary-downloader.git
cd mapillary-downloader

python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt
pip install -e .
```

Use the editable install (`-e`). It makes the `mapillary-download` command run the code in your working folder, so edits take effect immediately, and it avoids `ModuleNotFoundError: mapillary_downloader`.

## Set up your token

Create a `.env` file in the project root:

```
MAPILLARY_TOKEN=MLY|your_token_here
```

Add `.env` to your `.gitignore` and never commit it or paste it into issues, chats or scripts. If a token is ever exposed, revoke it in the dashboard and generate a new one.

## Usage

### Command line

```bash
mapillary-download \
    --token "$MAPILLARY_TOKEN" \
    --corners "23.800458, 90.419135" "23.769444, 90.432567" \
    --output ./downloads
```

| Option | Required | Description |
|---|---|---|
| `--token` | yes | Mapillary access token. Quote it: `\|` is a pipe in the shell. |
| `--corners` | yes | Two opposite corners as `lat, lon`, copied from the map. |
| `--username` | no | Only download images by this Mapillary user. |
| `--output` | no | Output directory (default `./downloads`). |
| `--limit` | no | Maximum number of images to download (default `10000`). |

Run `mapillary-download --help` for the same list.

### How to enter corners

Copy each corner from Mapillary with a right-click and paste it. All of these are equivalent:

```bash
--corners "23.800458, 90.419135" "23.769444, 90.432567"
--corners "23.800458, 90.419135 23.769444, 90.432567"
--corners 23.800458, 90.419135 23.769444, 90.432567
```

- Any two **opposite** corners work (top-left and bottom-right, or the other diagonal, in either order).
- Always paste points as `lat, lon`, the way the map gives them. The tool only auto-corrects a swapped pair when the first number cannot be a latitude (above 90), which is true for most of Asia and Europe east of 90°E but not everywhere.
- Two points on the same latitude or longitude describe a line, not a rectangle, and are rejected.

### Using a shell script

A `run.sh` keeps long commands readable:

```bash
#!/bin/bash

export PYTHONPATH=.

set -a
source .env
set +a

if [ -z "${MAPILLARY_TOKEN}" ]; then
    echo "MAPILLARY_TOKEN is empty. Add it to .env"
    exit 1
fi

BBOX="23.800458, 90.419135, 23.769444, 90.432567"

mapillary-download \
    --token "${MAPILLARY_TOKEN}" \
    --corners "${BBOX}" \
    --username "some_user" \
    --output ./downloads/my_area
```

Do not put a comment line between `\` continuation lines. A comment swallows its own trailing `\`, ends the command early, and the next line runs as a separate command.

## Output

```
downloads/
├── images/
│   └── <image_id>.jpg
└── jsons/
    └── <image_id>.json
```

Each JSON file looks like this:

```json
{
  "image_name": "123456789.jpg",
  "latitude": 23.7851,
  "longitude": 90.4258,
  "captured_at": 1700000000000,
  "heading": 87.3,
  "camera_parameters": [0.5, 0.0, 0.0],
  "camera_type": "perspective",
  "computed_rotation": [0.1, 0.2, 0.3],
  "annotations": []
}
```

`annotations` is an empty list reserved for your own labels.

## Batch processing for research grids

Mapillary limits how many images one request returns and how large a search box can be, so large study areas should be split into smaller grid cells. `run_downloads.py` downloads one folder per cell.

1. Create `downloads/study_area_segments.txt` with one cell per line, as `ID,min_lon,min_lat,max_lon,max_lat`:

   ```
   1,90.408544,23.735530,90.420152,23.744535
   2,90.420152,23.735530,90.431760,23.744535
   ```

2. Make sure `MAPILLARY_TOKEN` is in `.env`.
3. Run:

   ```bash
   python3 run_downloads.py
   ```

Images for each cell go to `downloads/<ID>/`. Cells that fail are reported and skipped, and the rest continue. The script uses `--limit 1000` per cell; change it in `run_downloads.py` if you need a different cap.

## Python API

```python
import os
from dotenv import load_dotenv
from mapillary_downloader.downloader import MapillaryDownloader
from mapillary_downloader.utils import bbox_from_text

load_dotenv()
downloader = MapillaryDownloader(os.environ["MAPILLARY_TOKEN"])

# Corners copied from the map (lat, lon)
bbox = bbox_from_text("23.800458, 90.419135, 23.769444, 90.432567")

image_ids = downloader.get_images_in_bbox(bbox, username=None, limit=500)

for image_id in image_ids:
    try:
        downloader.download_image(image_id, output_dir="./downloads/area_1")
    except Exception as e:
        print(f"Skipping {image_id}: {e}")
```

See [API_Docs.md](API_Docs.md) for the full reference.

## Known limitations

- **Per-request cap.** One API call returns a limited number of images. If the box holds more, you only get the first batch. Use smaller boxes or the batch grid.
- **Username filter is applied after the API responds.** The tool requests the creator of each image and filters locally, so a user whose images are not in the returned batch gives zero results. Use a tighter box around where they captured.
- **Large boxes can fail.** Mapillary rejects search areas that are too large. If you get an error, shrink the box.
- **Sequential downloads.** Images download one at a time to stay within rate limits.
- **No resume.** Re-running downloads everything again and overwrites files with the same ID.
- **The CLI stops on the first error.** In the Python API you can catch errors per image, as in the example above.

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| `500 Server Error` and the URL ends in `access_token=` | The token is empty. Check that `.env` is loaded and `MAPILLARY_TOKEN` is set. |
| `ModuleNotFoundError: mapillary_downloader` | Install with `pip install -e .` from the project root, or run with `PYTHONPATH=.`. |
| `argument --corners: expected ...` | Check the quoting of your points and that the line is not cut off. Four numbers in total are required. |
| `--username: command not found` | A `\` is missing or followed by a space, or a comment line sits inside the command. |
| `Found 0 images` | Nothing in the box, the username has no images in the returned batch, or the points were entered as `lon, lat` outside the auto-swap range. |
| Token with `\|` breaks in `.env` | Wrap the value in quotes: `MAPILLARY_TOKEN="MLY\|..."`. |

## Project structure

```
mapillary-downloader/
├── mapillary_downloader/
│   ├── downloader.py      # API client and download logic
│   └── utils.py           # coordinate parsing and bbox helpers
├── scripts/
│   └── download_bbox.py   # CLI entry point
├── run_downloads.py       # batch download over a grid file
├── run.sh                 # example runner
├── setup.py
└── downloads/             # default output
```

## License

MIT