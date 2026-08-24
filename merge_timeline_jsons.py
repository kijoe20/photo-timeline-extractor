#!/usr/bin/env python3
"""
Timeline JSON Merger Utility

Description:
  Combines multiple Timeline JSON files (e.g., timeline_01.json, timeline_02.json)
  generated from different photo albums or sources into a single, chronologically
  sorted, and optionally deduplicated Timeline.json file.

Dependencies:
  Standard Python library only (built-in json, argparse, pathlib, glob).
"""

import argparse
import glob
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple


def extract_records(file_path: Path) -> List[Dict[str, Any]]:
    """
    Reads a JSON file and extracts location records regardless of format.
    Handles both {"locations": [...]} objects and direct [...] arrays.
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if isinstance(data, dict):
            # Format 1: {"locations": [...]}
            if "locations" in data and isinstance(data["locations"], list):
                return data["locations"]
            # Alternate Google Takeout format key fallback
            elif "rawSignals" in data and isinstance(data["rawSignals"], list):
                return data["rawSignals"]
            else:
                print(f"Warning: '{file_path.name}' is a dict but does not contain 'locations' key. Skipping.")
                return []
        elif isinstance(data, list):
            # Format 2: Direct list of location objects [...]
            return data
        else:
            print(f"Warning: Unexpected JSON root type in '{file_path.name}'. Skipping.")
            return []

    except json.JSONDecodeError as e:
        print(f"Error reading '{file_path.name}': Invalid JSON format ({e})")
        return []
    except Exception as e:
        print(f"Error reading '{file_path.name}': {e}")
        return []


def process_and_merge_records(
    file_records_map: Dict[Path, List[Dict[str, Any]]],
    dedupe: bool = True
) -> Tuple[List[Dict[str, Any]], int]:
    """
    Merges location records from multiple files, removes duplicates, and sorts by timestamp.
    Returns (merged_records, duplicate_count).
    """
    all_records: List[Dict[str, Any]] = []
    seen_keys: Set[Tuple[Any, Any, Any]] = set()
    duplicate_count = 0

    for file_path, records in file_records_map.items():
        for item in records:
            if not isinstance(item, dict):
                continue

            ts = item.get("timestamp") or item.get("time")
            lat = item.get("latitudeE7") or item.get("latitude")
            lon = item.get("longitudeE7") or item.get("longitude")

            if dedupe and ts is not None and lat is not None and lon is not None:
                # Deduplicate based on unique timestamp and coordinate combination
                dedupe_key = (str(ts), int(lat) if isinstance(lat, (int, float)) else lat, int(lon) if isinstance(lon, (int, float)) else lon)
                if dedupe_key in seen_keys:
                    duplicate_count += 1
                    continue
                seen_keys.add(dedupe_key)

            all_records.append(item)

    # Sort chronologically by timestamp (fallback to empty string if missing)
    all_records.sort(key=lambda x: str(x.get("timestamp") or x.get("time") or ""))

    return all_records, duplicate_count


def main():
    parser = argparse.ArgumentParser(
        description="Merge multiple timeline JSON files into one single sorted Timeline.json."
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        help="Input JSON files, wildcard patterns (e.g., timeline_*.json), or directory paths containing JSONs."
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        default="merged_timeline.json",
        help="Output destination path (default: merged_timeline.json)"
    )
    parser.add_argument(
        "--no-dedupe",
        action="store_true",
        help="Disable automatic deduplication of records with matching timestamp and coordinates"
    )
    parser.add_argument(
        "--format",
        choices=["locations_object", "direct_array"],
        default="locations_object",
        help="Output JSON structure style (default: locations_object)"
    )

    args = parser.parse_args()

    target_files: List[Path] = []
    for item in args.inputs:
        # Check if argument is a glob pattern or direct path
        matched_paths = [Path(p) for p in glob.glob(item)]
        if not matched_paths:
            p = Path(item)
            if p.is_dir():
                # Grab all JSON files in specified folder
                target_files.extend(sorted(p.glob("*.json")))
            elif p.is_file():
                target_files.append(p)
            else:
                print(f"Warning: File or path pattern not found: {item}")
        else:
            for p in matched_paths:
                if p.is_dir():
                    target_files.extend(sorted(p.glob("*.json")))
                elif p.is_file():
                    target_files.append(p)

    # Eliminate duplicate file paths from input list
    unique_target_files = list(dict.fromkeys(target_files))

    if not unique_target_files:
        print("Error: No valid JSON files found to merge.")
        sys.exit(1)

    print(f"Found {len(unique_target_files)} file(s) to process:")
    
    file_records_map: Dict[Path, List[Dict[str, Any]]] = {}
    total_raw_records = 0

    for file_path in unique_target_files:
        records = extract_records(file_path)
        file_records_map[file_path] = records
        count = len(records)
        total_raw_records += count
        print(f"  - {file_path.name}: {count} location entries")

    print(f"\nTotal raw entries collected: {total_raw_records}")

    merged_records, duplicate_count = process_and_merge_records(
        file_records_map,
        dedupe=not args.no_dedupe
    )

    if not args.no_dedupe and duplicate_count > 0:
        print(f"Removed {duplicate_count} duplicate entry/entries.")

    print(f"Final merged dataset contains {len(merged_records)} unique, chronologically ordered entries.")

    if args.format == "locations_object":
        output_payload = {"locations": merged_records}
    else:
        output_payload = merged_records

    output_path = Path(args.output)
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(output_payload, f, indent=2)
        print(f"\nSuccess! Written merged timeline file to: {output_path.resolve()}")
    except Exception as e:
        print(f"Error writing output file '{output_path}': {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()