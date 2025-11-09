"""
Configuration Constants for Camera Streaming App
Modify these values to customize the application behavior
"""

# ====== AUTHENTICATION SETTINGS ======
USERNAME = 'admin'
PASSWORD = '5242111'

# ====== SERVER SETTINGS ======
HOST = '0.0.0.0'  # Listen on all network interfaces
PORT = 5000
SSL_CERT = 'cert.pem'
SSL_KEY = 'key.pem'

# ====== CAMERA SETTINGS ======
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_FORMAT = "RGB888"
CAMERA_FLIP = -1  # -1 = flip both horizontal and vertical (upside-down)
                  # 0 = flip vertical only
                  # 1 = flip horizontal only
                  # None = no flip

# ====== VIDEO STREAM COMPRESSION ======
# These settings affect bandwidth usage for live streaming

STREAM_JPEG_QUALITY = 70  # JPEG quality for video stream (1-100)
                          # Lower = less bandwidth, lower quality
                          # Higher = more bandwidth, better quality
                          # Recommended ranges:
                          # 50-60: Low bandwidth (mobile/slow networks)
                          # 70-80: Balanced (default)
                          # 85-95: High quality (fast local network)

STREAM_RESOLUTION_SCALE = 1.0  # Scale stream resolution (0.1-1.0)
                               # 1.0 = full resolution (640x480)
                               # 0.75 = 75% size (480x360) 
                               # 0.5 = 50% size (320x240) - saves ~75% bandwidth
                               # Lower = less bandwidth, smaller view

STREAM_MAX_FPS = 30  # Maximum frames per second for stream
                     # Lower FPS = less bandwidth
                     # Recommended:
                     # 10-15: Low bandwidth, choppy but usable
                     # 20-25: Balanced
                     # 30: Smooth (default)

# ====== MOTION DETECTION SETTINGS ======
MOTION_COOLDOWN = 10  # Seconds between motion captures

# Motion Detection Sensitivity (lower = more sensitive)
MOTION_THRESHOLD = 20  # Pixel difference threshold (0-255)
                       # Lower values = more sensitive to small changes
                       # Recommended range: 15-40
                       # 15 = very sensitive (may trigger on shadows)
                       # 20 = more sensitive (current)
                       # 25 = balanced
                       # 40 = less sensitive (only major movements)

MOTION_MIN_AREA = 300  # Minimum contour area to consider as motion (pixels)
                       # Lower values = detect smaller movements
                       # Higher values = only detect larger movements
                       # Recommended range: 300-1000
                       # 300 = detect small objects (current)
                       # 500 = balanced
                       # 1000 = only large objects/movements

MOTION_BLUR_SIZE = 21  # Gaussian blur kernel size (must be odd number)
                       # Larger values = smoother, less noise-sensitive
                       # Recommended: 11, 15, 21 (default), 25

MOTION_DILATE_ITERATIONS = 2  # Number of dilation iterations
                              # Higher values = fill more gaps in motion areas
                              # Recommended range: 1-3

# Peak Motion Detection (prevents capturing subjects entering frame)
MOTION_WARMUP_FRAMES = 10  # Number of consecutive motion frames before starting to track
                           # This ensures subject is fully in frame
                           # Recommended: 5-15 frames
                           # At 30fps: 10 frames ≈ 0.33 seconds

MOTION_TRACKING_FRAMES = 30  # After warmup, track motion for this many frames
                             # and capture the frame with maximum motion
                             # Recommended: 20-60 frames  
                             # At 30fps: 30 frames = 1 second of tracking

MOTION_USE_PEAK_DETECTION = True  # If True, uses peak motion detection
                                  # If False, captures immediately after warmup

# ====== STORAGE SETTINGS ======
CAPTURES_DIR = 'captures'
CAPTURE_FILENAME_FORMAT = 'motion_%Y%m%d_%H%M%S.jpg'  # strftime format

# Compression for saved motion captures
CAPTURE_QUALITY = 85  # JPEG quality (1-100)
                      # Lower = smaller files, lower quality
                      # Higher = larger files, better quality
                      # Recommended ranges:
                      # 70-75: Good compression (~100-200KB per image)
                      # 80-85: Balanced (default, ~200-400KB per image)
                      # 90-95: High quality (~400-800KB per image)
                      # 100: Maximum quality, minimal compression

CAPTURE_RESOLUTION_SCALE = 1.0  # Scale saved image resolution (0.1-1.0)
                                # 1.0 = full camera resolution
                                # 0.75 = 75% size (saves ~45% storage)
                                # 0.5 = 50% size (saves ~75% storage)

# ====== OBJECT DETECTION SETTINGS ======
YOLO_ENABLED = True  # Enable/disable YOLOv8 object detection on motion captures
YOLO_MODEL = 'yolov8n.pt'  # YOLOv8 model ('yolov8n.pt' = nano, fastest)
                           # Other options: yolov8s.pt, yolov8m.pt (larger, slower, more accurate)
YOLO_CONFIDENCE = 0.5  # Confidence threshold for detections (0.0-1.0)
                       # Lower = more detections (with more false positives)
                       # Higher = fewer detections (higher confidence only)
                       # Recommended: 0.3-0.7
YOLO_DEVICE = 'cpu'  # Device to run inference on ('cpu' or 'cuda')
                     # Use 'cuda' if GPU available for faster inference

# ====== DEBUG SETTINGS ======
DEBUG_MODE = False  # Set to True to see motion detection debug info
FLASK_DEBUG = False  # Set to True for Flask debug mode (NOT recommended in production)

