# Photo to Google Timeline JSON Extractor

Extract EXIF datetime and GPS metadata from photos (JPG, PNG, HEIC, WEBP, TIFF) and convert them into a `Timeline.json` file compatible with the google-timeline-visualizer.

## Table of contents

- [Features](#features)
- [Quick start](#quick-start)
- [Conda setup (recommended)](#conda-setup-recommended)
- [Usage](#usage)
- [Options](#options)
- [Examples](#examples)
- [Merge multiple Timeline files](#merge-multiple-timeline-files)
- [Visualizing the output](#visualizing-the-output)
- [Contributing](#contributing)
- [License](#license)

---

## Features

- Multi-format support: JPG, PNG, HEIC, WEBP, TIFF
- Converts GPS coordinates to Google Location History E7 format (`latitudeE7`, `longitudeE7`)
- Converts EXIF datetimes to ISO 8601 timestamps
- Recursive directory scanning (optional)

## Quick start

Clone the repository and install dependencies with `pip`:

```bash
git clone https://github.com/YOUR_USERNAME/photo-timeline-extractor.git
cd photo-timeline-extractor
pip install -r requirements.txt
```

See the [Conda setup (recommended)](#conda-setup-recommended) if you want a reproducible environment.

## Conda setup (recommended)

Create the environment from the included `environment.yml` (uses `conda-forge`):

```bash
conda env create -f environment.yml
conda activate photo-timeline-extractor
```

Or create a minimal Conda environment and use `pip`:

```bash
conda create -n photo-timeline-extractor python=3.11 pip
conda activate photo-timeline-extractor
pip install -r requirements.txt
```

To update the environment after changing dependencies:

```bash
conda env update -f environment.yml --prune
```

## Usage

Run the extractor and point it at your photo directory:

```bash
python photo_timeline_extractor.py /path/to/your/photos -o Timeline.json
```

By default the script scans subdirectories. Add `--no-recursive` to limit to the top-level directory.

## Options

| Flag | Description | Default |
|---|---|---:|
| `input_dir` | Path to directory containing photos (required) | — |
| `-o`, `--output` | Destination path for the JSON output | `Timeline.json` |
| `--no-recursive` | Disable scanning subdirectories | `False` |
| `--format` | JSON structure (`locations_object` or `direct_array`) | `locations_object` |

## Examples

- Basic:

```bash
python photo_timeline_extractor.py ~/Pictures -o Timeline.json
```

- Non-recursive:

```bash
python photo_timeline_extractor.py ~/Pictures -o Timeline.json --no-recursive
```

## Merge multiple Timeline files

If you produced multiple timeline JSON files (e.g., from separate albums) you can merge them into one chronological, deduplicated output using `merge_timeline_jsons.py`:

```bash
# Pass individual files
python merge_timeline_jsons.py timeline_01.json timeline_02.json -o CombinedTimeline.json

# Use wildcards
python merge_timeline_jsons.py timeline_*.json -o CombinedTimeline.json

# Or pass a directory containing JSON files
python merge_timeline_jsons.py /path/to/json_folder/ -o CombinedTimeline.json
```

Merge script options:

| Flag | Description | Default |
|---|---|---:|
| `inputs` | File paths, wildcard patterns, or a directory (required) | — |
| `-o`, `--output` | Destination path for merged output | `merged_timeline.json` |
| `--no-dedupe` | Disable duplicate coordinate/timestamp removal | `False` |
| `--format` | JSON structure (`locations_object` or `direct_array`) | `locations_object` |

## Visualizing the output

Use the google-timeline-visualizer to view the `Timeline.json`:

```bash
git clone https://github.com/mahlernim/google-timeline-visualizer.git
cd google-timeline-visualizer
python visualizer.py --input /path/to/Timeline.json
```

## Contributing

PRs and issues are welcome. Please open issues for feature requests or bugs.

## License

This project is licensed under the MIT License.