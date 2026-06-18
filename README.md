# PerfectCrop

Local video object detection and auto-cropping system powered by YOLOv8.  
Detects objects in every frame, calculates the average centre position, then crops and re-encodes the video focused on that point.

## Features

- YOLOv8 object detection (auto-downloads weights)
- GPU (CUDA) and CPU support
- Configurable crop size, padding, and output codec
- Scene change detection
- JSON export of all frame detections and crop metadata
- Timestamped log files
- YAML-based configuration

## Requirements

- Python 3.9+
- FFmpeg installed and on PATH
- (Optional) CUDA-capable GPU for faster detection

## Installation

```bash
cd perfectcrop
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Quick Start

### Crop a video

```bash
python src/main.py crop videos/input.mp4 --output cropped/output.mp4
```

### Detect only (no crop)

```bash
python src/main.py detect videos/input.mp4 --output detections.json
```

### Detect scene changes

```bash
python src/main.py scenes videos/input.mp4 --output scenes.json --threshold 20
```

### Generate a config file

```bash
python src/main.py config --output my_config.yaml
```

### Use a custom config

```bash
python src/main.py crop videos/input.mp4 --output cropped/out.mp4 --config my_config.yaml
```

## Output Files

After `crop videos/test.mp4 --output cropped/output.mp4`:

| File | Description |
|---|---|
| `cropped/output.mp4` | Cropped + re-encoded video |
| `cropped/output_detections.json` | Per-frame detection data |
| `cropped/output_metadata.json` | Crop stats, centre position, timing |
| `logs/test_YYYYMMDD_HHMMSS.log` | Processing log |

## Configuration

Edit `config/default.yaml` or pass `--config your_config.yaml`:

```yaml
detection:
  model: "yolov8m"       # nano/small/medium/large/xlarge
  confidence: 0.5
  device: "cuda"         # or "cpu"
  classes: null          # null = all classes, or e.g. ["person", "car"]

cropping:
  output_size: [720, 720]
  padding: 0.1           # 10% extra padding around crop window

output:
  codec: "libx265"
  crf: 18                # lower = higher quality
  preset: "slow"
```

## Running Tests

```bash
pytest tests/ -v
```

## Troubleshooting

| Problem | Solution |
|---|---|
| `ffmpeg not found` | Install FFmpeg: https://ffmpeg.org/download.html |
| CUDA out of memory | Set `device: "cpu"` in config |
| No detections | Lower `confidence` threshold or change `classes` |
| Slow processing | Use `yolov8n` (nano) model for speed |

## Performance

| Model | Speed (CPU) | Speed (GPU) | mAP50 |
|---|---|---|---|
| yolov8n | ~12 fps | ~120 fps | 37.3 |
| yolov8m | ~4 fps | ~60 fps | 50.2 |
| yolov8x | ~1 fps | ~25 fps | 53.9 |
