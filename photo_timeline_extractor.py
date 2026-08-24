#!/usr/bin/env python3
"""
Photo EXIF Location Extractor for Google Timeline Visualizer

Description:
  Scans a directory of photos (JPG, PNG, HEIC, WEBP, TIFF), extracts EXIF 
  timestamp and GPS metadata, and exports a Timeline.json file compatible 
  with mahlernim/google-timeline-visualizer.

Dependencies:
  pip install Pillow pillow-heif
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from PIL import Image, ExifTags
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
        HEIF_SUPPORT = True
    except ImportError:
        HEIF_SUPPORT = False
except ImportError:
    print("Error: Required library 'Pillow' is missing.")
    print("Please install dependencies using: pip install -r requirements.txt")
    sys.exit(1)


def convert_dms_to_dd(dms_tuple: Tuple[float, float, float], ref: str) -> float:
    """Converts Degrees, Minutes, Seconds (DMS) tuple to Decimal Degrees (DD)."""
    try:
        deg = float(dms_tuple[0])
        minutes = float(dms_tuple[1])
        sec = float(dms_tuple[2])
        
        dd = deg + (minutes / 60.0) + (sec / 3600.0)
        if ref.upper() in ['S', 'W']:
            dd *= -1.0
        return dd
    except (TypeError, ValueError, IndexError):
        return 0.0


def extract_exif_metadata(image_path: Path) -> Optional[Dict[str, Any]]:
    """Extracts DateTime and GPS coordinates from an image file."""
    try:
        with Image.open(image_path) as img:
            exif_data = img.getexif()
            if not exif_data:
                return None

            gps_info = exif_data.get_ifd(ExifTags.Base.GPSInfo) if hasattr(ExifTags.Base, 'GPSInfo') else {}
            
            # Extract DateTime (DateTimeOriginal [36867], DateTimeDigitized [36868], DateTime [306])
            dt_str = exif_data.get(36867) or exif_data.get(36868) or exif_data.get(306)
            
            if not dt_str:
                return None

            dt_parsed = None
            for dt_fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y:%m:%d %H:%M:%S%z"):
                try:
                    dt_parsed = datetime.strptime(str(dt_str).strip(), dt_fmt)
                    break
                except ValueError:
                    continue

            if not dt_parsed:
                return None

            iso_timestamp = dt_parsed.strftime("%Y-%m-%dT%H:%M:%SZ")

            # Extract GPS Latitude and Longitude
            lat_ref = gps_info.get(1)
            lat_dms = gps_info.get(2)
            lon_ref = gps_info.get(3)
            lon_dms = gps_info.get(4)

            if not (lat_ref and lat_dms and lon_ref and lon_dms):
                return None

            lat_dd = convert_dms_to_dd(lat_dms, lat_ref)
            lon_dd = convert_dms_to_dd(lon_dms, lon_ref)

            # Convert to Google E7 format
            lat_e7 = int(round(lat_dd * 1e7))
            lon_e7 = int(round(lon_dd * 1e7))

            return {
                "timestamp": iso_timestamp,
                "latitudeE7": lat_e7,
                "longitudeE7": lon_e7,
                "accuracy": 15
            }

    except Exception:
        return None


def scan_photos_directory(dir_path: Path, recursive: bool = True) -> List[Dict[str, Any]]:
    """Scans directory for supported image files and extracts location data."""
    supported_extensions = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tiff", ".tif"}
    
    if not HEIF_SUPPORT:
        print("Notice: 'pillow-heif' is not installed. HEIC/HEIF files will be skipped.")

    pattern = "**/*" if recursive else "*"
    records = []
    scanned_count = 0
    match_count = 0

    print(f"Scanning directory: {dir_path.resolve()} ...")
    for filepath in dir_path.glob(pattern):
        if filepath.is_file() and filepath.suffix.lower() in supported_extensions:
            scanned_count += 1
            meta = extract_exif_metadata(filepath)
            if meta:
                records.append(meta)
                match_count += 1

    print(f"Processed {scanned_count} image files.")
    print(f"Extracted GPS data from {match_count} photos.")
    
    records.sort(key=lambda x: x["timestamp"])
    return records


def main():
    parser = argparse.ArgumentParser(
        description="Extract date and location from photos and output Timeline.json for google-timeline-visualizer."
    )
    parser.add_argument("input_dir", type=str, help="Path to folder containing photos")
    parser.add_argument("-o", "--output", type=str, default="Timeline.json", help="Output JSON path")
    parser.add_argument("--no-recursive", action="store_true", help="Do not scan subdirectories")
    parser.add_argument(
        "--format",
        choices=["locations_object", "direct_array"],
        default="locations_object",
        help="JSON format structure"
    )

    args = parser.parse_args()
    input_path = Path(args.input_dir)

    if not input_path.exists() or not input_path.is_dir():
        print(f"Error: Input path '{args.input_dir}' is not a valid directory.")
        sys.exit(1)

    records = scan_photos_directory(input_path, recursive=not args.no_recursive)

    if not records:
        print("No EXIF location metadata found.")
        sys.exit(0)

    if args.format == "locations_object":
        output_data = {"locations": records}
    else:
        output_data = records

    output_path = Path(args.output)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2)

    print(f"\nGenerated '{output_path.resolve()}' with {len(records)} entries!")


if __name__ == "__main__":
    main()