#!/usr/bin/env python3
"""
Universal Timeline JSON Merger

Merges multiple Timeline JSON files regardless of their format:
  - Legacy/Raw: {"locations": [...]}
  - Direct Array: [...]
  - Converted/Semantic: {"semanticSegments": [...]}

Outputs to either 'semantic' (default) or 'raw' format.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple


def parse_timestamp(ts: str) -> datetime:
    """Parses various ISO timestamp formats safely."""
    ts_clean = ts.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(ts_clean)
    except ValueError:
        for fmt in ("%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(ts, fmt)
            except ValueError:
                continue
    return datetime.min


def extract_normalized_points(file_path: Path) -> List[Dict[str, Any]]:
    """Extracts points from any supported JSON format into a unified structure."""
    points = []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"Error reading {file_path.name}: {e}")
        return []

    # Case 1: Semantic Segments format
    if isinstance(data, dict) and "semanticSegments" in data:
        for seg in data.get("semanticSegments", []):
            for pt in seg.get("timelinePath", []):
                t = pt.get("time")
                p = pt.get("point")
                if t and p:
                    # Parse degree strings: "22.4526156°, 113.9916307°"
                    try:
                        lat_str, lon_str = p.replace("°", "").split(",")
                        lat = float(lat_str.strip())
                        lon = float(lon_str.strip())
                        points.append({
                            "time": t,
                            "lat": lat,
                            "lon": lon,
                            "point": p,
                            "lat_e7": int(round(lat * 1e7)),
                            "lon_e7": int(round(lon * 1e7)),
                            "_dt": parse_timestamp(t)
                        })
                    except Exception:
                        continue

    # Case 2: Standard locations object or direct array
    else:
        raw_list = data.get("locations", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
        for loc in raw_list:
            t = loc.get("timestamp") or loc.get("time")
            if not t:
                continue

            lat = loc.get("latitude") or (loc["latitudeE7"] / 1e7 if "latitudeE7" in loc else None)
            lon = loc.get("longitude") or (loc["longitudeE7"] / 1e7 if "longitudeE7" in loc else None)

            if lat is not None and lon is not None:
                points.append({
                    "time": t,
                    "lat": lat,
                    "lon": lon,
                    "point": f"{lat:.7f}°, {lon:.7f}°",
                    "lat_e7": int(round(lat * 1e7)),
                    "lon_e7": int(round(lon * 1e7)),
                    "_dt": parse_timestamp(t)
                })

    return points


def build_semantic_output(points: List[Dict[str, Any]], max_gap_hours: float = 4.0) -> Dict[str, Any]:
    """Groups sorted points into semanticSegments."""
    if not points:
        return {"semanticSegments": []}

    segments = []
    current_segment = []
    seg_start = points[0]["time"]
    last_dt = points[0]["_dt"]

    for pt in points:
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


def build_raw_output(points: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Outputs standard Google Takeout locations format."""
    return {
        "locations": [
            {
                "timestamp": p["time"],
                "latitudeE7": p["lat_e7"],
                "longitudeE7": p["lon_e7"],
                "accuracy": 15
            }
            for p in points
        ]
    }


def main():
    parser = argparse.ArgumentParser(description="Merge multiple Timeline JSON files (any format).")
    parser.add_argument("inputs", nargs="+", help="JSON files or folders to merge")
    parser.add_argument("-o", "--output", default="Merged_Timeline.json", help="Output file path")
    parser.add_argument(
        "--format",
        choices=["semantic", "raw"],
        default="semantic",
        help="Output format style: 'semantic' (default) or 'raw'"
    )
    parser.add_argument(
        "--gap-hours",
        type=float,
        default=4.0,
        help="Max hours gap before splitting into a new segment (semantic format only)"
    )

    args = parser.parse_args()

    files = []
    for inp in args.inputs:
        p = Path(inp)
        if p.is_file() and p.suffix.lower() == ".json":
            files.append(p)
        elif p.is_dir():
            files.extend(p.glob("*.json"))

    if not files:
        print("No JSON files found to merge.")
        sys.exit(1)

    # Collect and deduplicate points across all files
    all_points = []
    seen = set()

    for f in files:
        pts = extract_normalized_points(f)
        for pt in pts:
            dedup_key = (pt["time"], pt["point"])
            if dedup_key not in seen:
                seen.add(dedup_key)
                all_points.append(pt)

    all_points.sort(key=lambda p: p["_dt"])

    if args.format == "semantic":
        result = build_semantic_output(all_points, max_gap_hours=args.gap_hours)
    else:
        result = build_raw_output(all_points)

    with open(args.output, "w", encoding="utf-8") as out:
        json.dump(result, out, indent=2, ensure_ascii=False)

    print(f"Successfully merged {len(files)} files into '{args.output}' ({len(all_points)} unique points).")


if __name__ == "__main__":
    main()