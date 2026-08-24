#!/usr/bin/env python3
"""
Timeline Format Converter
Converts raw locations/E7 timeline JSON into Google Semantic Segments format.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


def parse_timestamp(ts: str) -> datetime:
    """Parses various ISO timestamp formats."""
    # Normalize Z to +00:00 for fromisoformat compatibility
    ts_clean = ts.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(ts_clean)
    except ValueError:
        # Fallback for millisecond formats
        for fmt in ("%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(ts, fmt)
            except ValueError:
                continue
    return datetime.min


def locations_to_semantic_segments(locations: List[Dict[str, Any]], max_gap_hours: float = 4.0) -> Dict[str, Any]:
    """Transforms a flat list of location records into grouped semanticSegments."""
    if not locations:
        return {"semanticSegments": []}

    # Normalize entries
    valid_points = []
    for loc in locations:
        # Extract timestamp
        ts = loc.get("timestamp") or loc.get("time")
        if not ts:
            continue

        # Extract coordinates (E7 format or standard degrees)
        lat = loc.get("latitude") or (loc["latitudeE7"] / 1e7 if "latitudeE7" in loc else None)
        lon = loc.get("longitude") or (loc["longitudeE7"] / 1e7 if "longitudeE7" in loc else None)

        # Direct degree string fallback if already formatted
        if "point" in loc:
            point_str = loc["point"]
        elif lat is not None and lon is not None:
            point_str = f"{lat:.7f}°, {lon:.7f}°"
        else:
            continue

        valid_points.append({
            "point": point_str,
            "time": ts,
            "_dt": parse_timestamp(ts)
        })

    valid_points.sort(key=lambda p: p["_dt"])

    if not valid_points:
        return {"semanticSegments": []}

    # Group into segments based on time gap
    segments = []
    current_segment = []
    seg_start = valid_points[0]["time"]
    last_dt = valid_points[0]["_dt"]

    for pt in valid_points:
        dt = pt["_dt"]
        if (dt - last_dt).total_seconds() > (max_gap_hours * 3600):
            if current_segment:
                segments.append({
                    "startTime": seg_start,
                    "endTime": current_segment[-1]["time"],
                    "timelinePath": [{"point": p["point"], "time": p["time"]} for p in current_segment]
                })
            current_segment = []
            seg_start = pt["time"]

        current_segment.append(pt)
        last_dt = dt

    if current_segment:
        segments.append({
            "startTime": seg_start,
            "endTime": current_segment[-1]["time"],
            "timelinePath": [{"point": p["point"], "time": p["time"]} for p in current_segment]
        })

    return {"semanticSegments": segments}


def convert_file(input_path: Path, output_path: Path, gap_hours: float):
    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Extract location list from object or direct array
    if isinstance(data, dict):
        if "locations" in data:
            raw_locations = data["locations"]
        elif "semanticSegments" in data:
            print(f"'{input_path.name}' is already in semanticSegments format.")
            return
        else:
            raw_locations = [data]
    elif isinstance(data, list):
        raw_locations = data
    else:
        print("Unrecognized JSON structure.")
        return

    result = locations_to_semantic_segments(raw_locations, max_gap_hours=gap_hours)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    num_segments = len(result["semanticSegments"])
    total_points = sum(len(s.get("timelinePath", [])) for s in result["semanticSegments"])
    print(f"Converted '{input_path.name}' -> '{output_path.name}' ({num_segments} segments, {total_points} points).")


def main():
    parser = argparse.ArgumentParser(description="Convert raw Timeline JSON to Google Takeout semanticSegments format.")
    parser.add_argument("input", type=str, help="Input JSON file")
    parser.add_argument("-o", "--output", type=str, help="Output JSON path (default: <input>_semantic.json)")
    parser.add_argument("--gap-hours", type=float, default=4.0, help="Hours between points to split segments (default: 4.0)")

    args = parser.parse_args()
    in_path = Path(args.input)

    if not in_path.exists():
        print(f"File not found: {in_path}")
        sys.exit(1)

    out_path = Path(args.output) if args.output else in_path.with_name(f"{in_path.stem}_semantic.json")
    convert_file(in_path, out_path, args.gap_hours)


if __name__ == "__main__":
    main()