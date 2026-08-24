# Photo to Google Timeline JSON Extractor

Extract EXIF datetime and GPS metadata from photos (JPG, PNG, HEIC, WEBP, TIFF) and convert them into a `Timeline.json` file compatible with the google-timeline-visualizer.

## Features

- **Multi-format support**: Handles common image formats and iOS `.HEIC` files.
- **E7 coordinate format**: Converts GPS coordinates (DMS) to Google Location History E7 format (`latitudeE7`, `longitudeE7`).
- **ISO 8601 timestamps**: Converts EXIF datetime records into ISO 8601 formatted timestamps.
- **Recursive scanning**: Optionally scans subdirectories for photos.

## Installation

Clone this repository:

```bash
git clone https://github.com/YOUR_USERNAME/photo-timeline-extractor.git
cd photo-timeline-extractor
```

Install the required Python dependencies:

```bash
pip install -r requirements.txt
```

> Note: Handling `.heic` files may require additional system libraries depending on your platform.

## Usage

Run the extractor and point it at your photo directory:

```bash
python photo_timeline_extractor.py /path/to/your/photos -o Timeline.json
```

### Options

| Flag | Description | Default |
|---|---|---:|
| `input_dir` | Path to directory containing photos (required) | — |
| `-o`, `--output` | Destination path for the JSON output | `Timeline.json` |
| `--no-recursive` | Disable scanning subdirectories | `False` |
| `--format` | JSON structure (`locations_object` or `direct_array`) | `locations_object` |

## Visualizing Your Data

You can visualize the resulting `Timeline.json` with the google-timeline-visualizer:

```bash
git clone https://github.com/mahlernim/google-timeline-visualizer.git
cd google-timeline-visualizer
python visualizer.py --input /path/to/Timeline.json
```

## License

This project is open source and available under the MIT License.