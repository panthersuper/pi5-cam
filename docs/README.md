# Raspberry Pi Camera Streaming App with Motion Detection

A Flask-based web application for live camera streaming with motion detection on Raspberry Pi 5.

## Features

- 📹 Live camera streaming (upside-down flipped)
- 🔒 HTTPS with authentication (admin:5242111)
- 🚫 Localhost access bypasses authentication
- 🎯 Motion detection with automatic image capture
- ⏱️ 10-second cooldown between motion captures
- 📊 Live connection count display
- 🖼️ Motion capture gallery in web interface

## Requirements

- Raspberry Pi 5
- Camera Module (IMX708 or compatible)
- Python 3.7+

## Installation

1. Create virtual environment with system packages:
```bash
python3 -m venv --system-site-packages venv
```

2. Activate virtual environment:
```bash
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install Flask opencv-python numpy
```

## Running the Application

### Option 1: Systemd Service (Recommended - Auto-restart on failure)

The app is configured as a systemd service that starts automatically on boot and restarts on crashes.

```bash
# Control the service
cd /home/pwz/Documents/camera

./service-control.sh start       # Start the service
./service-control.sh stop        # Stop the service
./service-control.sh restart     # Restart the service
./service-control.sh status      # Check status
./service-control.sh logs        # View recent logs
./service-control.sh health      # Check health monitoring status
./service-control.sh healthlogs  # View health check logs
./service-control.sh healthcheck # Run manual health check

# Or use systemctl directly
sudo systemctl start camera-stream.service
sudo systemctl status camera-stream.service
```

**Benefits:**
- ✅ Starts automatically on boot
- ✅ Auto-restarts on crash (up to 5 times in 200 seconds)
- ✅ Automatic health monitoring (checks every 2 minutes)
- ✅ Auto-restarts if app hangs or stops responding
- ✅ Runs in background as daemon
- ✅ Logs to `app.log` and `health-check.log`

See [SYSTEMD_SERVICE.md](SYSTEMD_SERVICE.md) for complete documentation.

### Option 2: Manual Run

1. Activate the virtual environment:
```bash
source venv/bin/activate
```

2. Start the application:
```bash
python3 app.py
```

Or use the convenience script:
```bash
./run.sh
```

### Accessing the Application

- From Raspberry Pi: `https://localhost:5000` (no login required)
- From other devices: `https://<raspberry-pi-ip>:5000` (login required)
  - Username: `admin`
  - Password: `5242111`

**Note:** You'll need to accept the self-signed SSL certificate warning in your browser.

## Project Structure

```
camera/
├── app.py                  # Main Flask application
├── constants.py           # Configuration settings (edit this!)
├── requirements.txt        # Python dependencies
├── run.sh                 # Easy startup script
├── service-control.sh     # Service control script
├── health-check.sh        # Health monitoring script
├── app.log                # Application logs
├── health-check.log       # Health check logs
├── cert.pem               # SSL certificate
├── key.pem                # SSL private key
├── captures/              # Motion-detected images saved here
├── templates/
│   ├── index.html        # Main page
│   └── login.html        # Login page
└── static/
    └── style.css         # Styling
```

## How It Works

### Camera Streaming
- Uses `picamera2` to capture frames from the camera
- Frames are flipped upside-down using `cv2.flip(frame, -1)`
- Streams as MJPEG format to the browser

### Motion Detection
- Uses **Peak Motion Detection** to capture subjects at optimal visibility
- 3-phase system:
  1. **Warmup**: Waits for subject to fully enter frame (~0.33s)
  2. **Tracking**: Monitors motion and finds frame with maximum motion (~1s)
  3. **Capture**: Saves the best frame with subject most visible
- Prevents capturing subjects just entering/exiting the frame
- Files are stored in `captures/` directory with timestamp
- Format: `motion_YYYYMMDD_HHMMSS.jpg`
- See [MOTION_DETECTION.md](MOTION_DETECTION.md) for detailed explanation and tuning

### Authentication
- HTTPS required for all connections
- Login with admin:5242111 (except localhost)
- Session-based authentication

### Connection Tracking
- Counts active video stream connections
- Updates every 3 seconds on the frontend
- Displayed in the header

### Health Monitoring
- Automatic health checks every 2 minutes
- Detects if app hangs or stops responding
- Automatically restarts service if unhealthy
- Logs all health checks to `health-check.log`
- View status with `./service-control.sh health`

## API Endpoints

- `GET /` - Main page (requires auth)
- `GET /login` - Login page
- `GET /logout` - Logout
- `GET /video_feed` - MJPEG stream (requires auth)
- `GET /connection_count` - JSON with current connection count
- `GET /captures_list` - JSON list of captured images
- `GET /captures/<filename>` - Serve captured image

## Configuration

All configuration is centralized in `constants.py`. Edit this file to customize the app:

### Authentication
```python
USERNAME = 'admin'          # Change username
PASSWORD = '5242111'        # Change password
```

### Motion Detection Sensitivity
```python
MOTION_THRESHOLD = 25       # Lower = more sensitive (15-40 recommended)
                           # 15 = very sensitive (may trigger on shadows)
                           # 25 = balanced (default)
                           # 40 = less sensitive (only major movements)

MOTION_MIN_AREA = 500      # Minimum pixels to detect (300-1000 recommended)
                           # Lower = detect smaller movements
                           # Higher = only large movements

MOTION_COOLDOWN = 10       # Seconds between captures
MOTION_BLUR_SIZE = 21      # Smoothing (11, 15, 21, or 25)
```

### Camera Settings
```python
CAMERA_WIDTH = 640         # Video width
CAMERA_HEIGHT = 480        # Video height
CAMERA_FLIP = -1          # -1 = upside-down, 0 = vertical, 1 = horizontal
```

### Storage
```python
CAPTURE_QUALITY = 95       # JPEG quality (1-100)
```

## Troubleshooting

### Camera not detected
```bash
# Check if camera is connected
ls -la /dev/video*

# Test with rpicam-still
rpicam-still -o test.jpg
```

### Port 5000 already in use
Change the port in `app.py`:
```python
app.run(host='0.0.0.0', port=8080, ...)
```

### Permission denied on /dev/video*
Add your user to the video group:
```bash
sudo usermod -a -G video $USER
```
Then log out and back in.

## License

MIT License - Feel free to modify and use as needed.

