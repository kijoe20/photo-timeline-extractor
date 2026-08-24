# Photo to Google Timeline Toolkit

A complete Python toolset to extract EXIF timestamps and GPS metadata from photos (JPG, PNG, HEIC, WEBP, TIFF), organize multi-album captures, and generate Timeline JSON files compatible with google-timeline-visualizer and modern Google Takeout formats.

## Table of contents

- [Toolkit overview](#toolkit-overview)
- [Supported formats](#supported-formats)
- [Quick start](#quick-start)
- [Conda setup (recommended)](#conda-setup-recommended)
- [Usage](#usage)
- [Examples](#examples)
- [Merge multiple Timeline files](#merge-multiple-timeline-files)
- [Visualizing the output](#visualizing-the-output)
- [Contributing](#contributing)
- [License](#license)

---

## Toolkit overview

Workflow (high level):

```
Photos (JPG/HEIC/PNG)
	│
	▼
[photo_timeline_extractor.py] ────────► Raw Timeline JSON (locations / latitudeE7)
	│                                      │
	▼                                      ▼
[convert_timeline_format.py]  ───────► Semantic Segments JSON (timelinePath / points)
	│                                      │
	└───────────────┬──────────────────────┘
			▼
	    [merge_timeline_jsons.py]
			│
			▼
	  Merged Master Timeline JSON ──► google-timeline-visualizer
```

Script responsibilities:

- `photo_timeline_extractor.py`: Extracts GPS and datetime metadata directly from image files and writes a raw Timeline JSON (legacy `locations` style or direct arrays).
- `convert_timeline_format.py`: Converts raw coordinate data into Google's modern `semanticSegments` format (groups points into `timelinePath` segments), applying time-gap based splitting.
- `merge_timeline_jsons.py`: Merges and deduplicates multiple JSON files across formats into a single master timeline JSON.

## Supported formats

| Format Type | Structure example | Coordinate representation | Typical use case |
|---|---|---|---|
| Semantic Segments (modern) | `{ "semanticSegments": [{ "timelinePath": [...] }] }` | Degree string (e.g. `"22.4526156°, 113.9916307°"`) | Modern Google Takeout, trip/path grouping |
| Legacy / Raw | `{ "locations": [{ "latitudeE7": ..., "longitudeE7": ... }] }` | E7 integer (e.g. `224526156`) | Legacy Google Location History visualizers |

---

## Quick start

Clone the repository and install dependencies:

```bash
git clone https://github.com/YOUR_USERNAME/photo-timeline-extractor.git
cd photo-timeline-extractor
pip install -r requirements.txt
```

See [Conda setup (recommended)](#conda-setup-recommended) for a reproducible environment.

## Conda setup (recommended)

Create the environment from the included `environment.yml` (uses `conda-forge`):

```bash
conda env create -f environment.yml
conda activate photo-timeline-extractor
```

Or create a minimal Conda environment and install the Python requirements:

```bash
conda create -n photo-timeline-extractor python=3.11 pip
conda activate photo-timeline-extractor
pip install -r requirements.txt
```

To update the environment after changing dependencies:

```bash
conda env update -f environment.yml --prune
```

---

## Usage

1) Extract metadata from photos (base raw Timeline JSON):

```bash
python photo_timeline_extractor.py /path/to/photos -o Timeline.json
```

Options (extractor):

- `input_dir`: Path to folder containing photos (required).
- `-o`, `--output`: Output file path (default: `Timeline.json`).
- `--no-recursive`: Prevent recursive subdirectory scanning.
- `--format`: Choose between `locations_object` or `direct_array`.

2) Convert raw Timeline JSON to semantic segments (trip grouping):

```bash
python convert_timeline_format.py Timeline.json -o Semantic_Timeline.json --gap-hours 4.0
```

Options (convert):

- `input`: Input JSON file (required).
- `-o`, `--output`: Output file path (default: `<input>_semantic.json`).
- `--gap-hours`: Maximum inactivity gap (hours) to split into a new trip segment (default: `4.0`).

3) Merge multiple Timeline files into a single master file:

```bash
# Merge specific files
python merge_timeline_jsons.py album1.json album2.json -o Merged_Timeline.json

# Merge an entire directory or use wildcards
python merge_timeline_jsons.py ./exported_jsons/ -o Master_Semantic.json --format semantic
```

Options (merge):

- `inputs`: File paths, wildcard patterns, or directory paths (required).
- `-o`, `--output`: Output destination (default: `Merged_Timeline.json`).
- `--format`: Output structure (`semantic` or `raw`, default: `semantic`).
- `--gap-hours`: Time threshold (hours) to split path segments (default: `4.0`).

---

## Examples

- Basic extractor:

```bash
python photo_timeline_extractor.py ~/Pictures -o Timeline.json
```

- Convert to semantic segments, splitting trips on 6-hour gaps:

```bash
python convert_timeline_format.py Timeline.json -o Semantic_Timeline.json --gap-hours 6.0
```

- Merge and produce semantic master timeline:

```bash
python merge_timeline_jsons.py timeline_*.json -o Master_Semantic.json --format semantic
```

---

## Visualizing the output

Import your final output into the google-timeline-visualizer:

```bash
git clone https://github.com/mahlernim/google-timeline-visualizer.git
cd google-timeline-visualizer
python visualizer.py --input /path/to/Merged_Timeline.json
```

---

## Contributing

PRs and issues are welcome. Please open issues for feature requests or bugs.

## License

This project is licensed under the MIT License.