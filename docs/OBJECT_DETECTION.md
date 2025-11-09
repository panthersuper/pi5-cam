# YOLOv8 Object Detection

This document describes the YOLOv8 object detection feature for motion-captured images.

## Overview

When motion is detected and an image is captured, the system automatically runs YOLOv8n (nano) object detection on the image and saves the detection results as a JSON file alongside the image.

## Features

- **Automatic Detection**: Runs on every motion-detected capture
- **COCO Labels**: Detects all 80 COCO object classes (person, car, dog, cat, etc.)
- **JSON Output**: Saves detections with class names, confidence scores, and bounding boxes
- **Fast**: YOLOv8n is optimized for speed (~100-300ms per image on CPU)
- **Non-blocking**: If detection fails, the capture still succeeds
- **Configurable**: All settings in `constants.py`

## Configuration

All YOLO settings are in `constants.py`:

```python
# ====== OBJECT DETECTION SETTINGS ======
YOLO_ENABLED = True           # Enable/disable detection
YOLO_MODEL = 'yolov8n.pt'     # Model: yolov8n, yolov8s, yolov8m, yolov8l, yolov8x
YOLO_CONFIDENCE = 0.5         # Confidence threshold (0.0-1.0)
YOLO_DEVICE = 'cpu'           # Device: 'cpu' or 'cuda' (if GPU available)
```

### Model Options

- `yolov8n.pt` - Nano (fastest, ~6MB, recommended for CPU)
- `yolov8s.pt` - Small (~22MB)
- `yolov8m.pt` - Medium (~50MB)
- `yolov8l.pt` - Large (~87MB)
- `yolov8x.pt` - Extra Large (~130MB, most accurate)

Larger models are more accurate but slower. For Raspberry Pi, nano (n) or small (s) recommended.

### Confidence Threshold

- `0.3` - More detections, may include false positives
- `0.5` - Balanced (default)
- `0.7` - Fewer detections, high confidence only

## How It Works

1. Motion is detected and image is captured (e.g., `motion_20251104_170000.jpg`)
2. YOLO model is loaded (cached after first detection)
3. Object detection runs on the captured image
4. Results are saved as JSON (e.g., `motion_20251104_170000.json`)
5. Console output shows number of objects detected

## Output Format

### Files Created

For each motion capture:
- `motion_YYYYMMDD_HHMMSS.jpg` - Original captured image
- `motion_YYYYMMDD_HHMMSS.json` - Detection results

### JSON Structure

```json
{
  "timestamp": "2025-11-04T17:00:00.123456",
  "image": "motion_20251104_170000.jpg",
  "model": "yolov8n.pt",
  "confidence_threshold": 0.5,
  "detections": [
    {
      "class": "person",
      "confidence": 0.87,
      "bbox": {
        "x1": 120.5,
        "y1": 80.3,
        "x2": 280.7,
        "y2": 400.1
      }
    },
    {
      "class": "car",
      "confidence": 0.92,
      "bbox": {
        "x1": 300.2,
        "y1": 150.6,
        "x2": 550.8,
        "y2": 380.4
      }
    }
  ],
  "count": 2
}
```

### Field Descriptions

- `timestamp` - ISO 8601 timestamp of detection
- `image` - Name of the associated image file
- `model` - YOLOv8 model used for detection
- `confidence_threshold` - Minimum confidence for detections
- `detections` - Array of detected objects
  - `class` - Object class name (from COCO dataset)
  - `confidence` - Detection confidence (0.0-1.0)
  - `bbox` - Bounding box coordinates in pixels
    - `x1, y1` - Top-left corner
    - `x2, y2` - Bottom-right corner
- `count` - Total number of objects detected

## COCO Classes

YOLOv8 can detect 80 object classes from the COCO dataset:

### People & Animals
person, bird, cat, dog, horse, sheep, cow, elephant, bear, zebra, giraffe

### Vehicles
bicycle, car, motorcycle, airplane, bus, train, truck, boat

### Outdoor Objects
traffic light, fire hydrant, stop sign, parking meter, bench

### Sports
sports ball, baseball bat, baseball glove, skateboard, surfboard, tennis racket, bottle, wine glass, cup, fork, knife, spoon, bowl

### Furniture & Indoor
chair, couch, potted plant, bed, dining table, toilet, tv, laptop, mouse, remote, keyboard, cell phone, microwave, oven, toaster, sink, refrigerator, book, clock, vase, scissors, teddy bear, hair drier, toothbrush

### Food
banana, apple, sandwich, orange, broccoli, carrot, hot dog, pizza, donut, cake

### Accessories
backpack, umbrella, handbag, tie, suitcase

### And more...

For the complete list, see: https://github.com/ultralytics/ultralytics/blob/main/ultralytics/cfg/datasets/coco.yaml

## Console Output

When object detection runs, you'll see:

```
Peak motion captured! Area: 5420px (2 objects), Saved: motion_20251104_170000.jpg
```

Or in debug mode:
```
Peak motion captured! Area: 5420px, Size: 85.2KB, Objects: 2, Saved: motion_20251104_170000.jpg
```

## First Run

On the first motion detection after enabling YOLO:
1. The YOLOv8n model will be automatically downloaded (~6MB)
2. Model is cached in `~/.cache/ultralytics/` for future use
3. Detection will be slightly slower on first run (~1-2 seconds)
4. Subsequent detections will be fast (~100-300ms)

## Performance

- **CPU (Raspberry Pi 5)**: ~100-300ms per image
- **Model Load**: ~1-2 seconds (once, cached)
- **Memory**: ~200-300MB additional RAM for model
- **Storage**: Minimal (~1-5KB per JSON file)

## Disabling Detection

To disable object detection:

```python
# In constants.py
YOLO_ENABLED = False
```

Then restart the service:
```bash
sudo systemctl restart camera-stream.service
```

## Troubleshooting

### Detection not running
- Check `constants.py`: ensure `YOLO_ENABLED = True`
- Check logs: `tail -f logs/app.log`
- Restart service: `sudo systemctl restart camera-stream.service`

### Model download fails
- Check internet connection
- Model downloads from GitHub on first use
- Manual download: The model will auto-download when needed

### Detection too slow
- Use smaller model: `YOLO_MODEL = 'yolov8n.pt'` (fastest)
- Reduce capture resolution: `CAPTURE_RESOLUTION_SCALE = 0.75`
- Note: Even with 300ms delay, it's acceptable with 10s cooldown

### Too many false positives
- Increase confidence threshold: `YOLO_CONFIDENCE = 0.7`

### Missing detections
- Lower confidence threshold: `YOLO_CONFIDENCE = 0.3`
- Use larger model: `YOLO_MODEL = 'yolov8s.pt'`

## Integration with Other Tools

The JSON format makes it easy to:
- Parse with Python's `json` module
- Query with `jq` command-line tool
- Import into databases
- Process with analytics tools
- Create dashboards

### Example: Count objects by class

```bash
# Using jq to count all detected people
cat captures/*.json | jq -s '[.[].detections[] | select(.class == "person")] | length'
```

### Example: Find high-confidence detections

```python
import json
import glob

for json_file in glob.glob('captures/*.json'):
    with open(json_file) as f:
        data = json.load(f)
        high_conf = [d for d in data['detections'] if d['confidence'] > 0.9]
        if high_conf:
            print(f"{data['image']}: {len(high_conf)} high-confidence objects")
```

## Notes

- Detection only runs on **motion-captured** images, not hourly captures
- Original images are never modified
- Detection runs synchronously but is fast enough not to impact performance
- Model runs on CPU by default (GPU support available if PyTorch with CUDA installed)

