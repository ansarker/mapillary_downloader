import argparse
from pathlib import Path
from mapillary_downloader.downloader import MapillaryDownloader
from mapillary_downloader.utils import bbox_from_text


def parse_args():
    parser = argparse.ArgumentParser(
        description="Download Mapillary images inside a rectangle defined by two corners"
    )
    parser.add_argument("--token", required=True, help="Mapillary API access token")
    parser.add_argument("--username", help="Download only images by this user")
    parser.add_argument(
        "--corners",
        nargs="+",
        required=True,
        metavar="LAT,LON",
        help="Two opposite corners as copied from the map, in any order. "
             "Example: --corners \"23.8103, 90.4125\" \"23.8203, 90.4225\"",
    )
    parser.add_argument("--output", default="./downloads", help="Output directory")
    parser.add_argument("--limit", type=int, default=10000, help="Max images to download")
    return parser.parse_args()


def main():
    args = parse_args()
    Path(args.output).mkdir(parents=True, exist_ok=True)

    try:
        bbox = bbox_from_text(" ".join(args.corners))
    except ValueError as e:
        raise SystemExit(f"Error: {e}")

    print(f"Bounding box (min_lon,min_lat,max_lon,max_lat): {bbox}")
    downloader = MapillaryDownloader(args.token)

    try:
        print(f"Fetching images{f' by @{args.username}' if args.username else ''}...")
        image_ids = downloader.get_images_in_bbox(
            bbox, username=args.username, limit=args.limit
        )

        print(f"Found {len(image_ids)} images. Downloading...")
        for img_id in image_ids:
            downloader.download_image(img_id, output_dir=args.output)

        print("Download completed successfully!")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()