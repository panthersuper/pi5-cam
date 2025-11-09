from flask import Flask, render_template, Response, jsonify, request, redirect, url_for, session, send_from_directory
from functools import wraps
import cv2
import numpy as np
from picamera2 import Picamera2
from datetime import datetime
import time
import os
import threading

# Import configuration constants
from constants import (
    USERNAME, PASSWORD, HOST, PORT, SSL_CERT, SSL_KEY,
    CAMERA_WIDTH, CAMERA_HEIGHT, CAMERA_FORMAT, CAMERA_FLIP,
    STREAM_JPEG_QUALITY, STREAM_RESOLUTION_SCALE, STREAM_MAX_FPS,
    MOTION_COOLDOWN, MOTION_THRESHOLD, MOTION_MIN_AREA, 
    MOTION_BLUR_SIZE, MOTION_DILATE_ITERATIONS,
    MOTION_WARMUP_FRAMES, MOTION_TRACKING_FRAMES, MOTION_USE_PEAK_DETECTION,
    CAPTURES_DIR, CAPTURE_FILENAME_FORMAT, CAPTURE_QUALITY, CAPTURE_RESOLUTION_SCALE,
    DEBUG_MODE, FLASK_DEBUG, YOLO_ENABLED, YOLO_MODEL, YOLO_CONFIDENCE, YOLO_DEVICE
)

app = Flask(__name__)
app.secret_key = 'raspberry_pi_camera_app_secret_key_2024'

# Global state
active_connections = 0
connection_lock = threading.Lock()
last_capture_time = 0
camera = None
previous_frame = None
yolo_model = None

# Motion tracking state
motion_warmup_count = 0      # Consecutive motion frames for warmup
motion_tracking_count = 0    # Frames tracked after warmup
best_motion_frame = None     # Frame with highest motion area
best_motion_area = 0         # Highest motion area detected
motion_state = "idle"        # States: "idle", "warming_up", "tracking"

# Ensure captures directory exists
os.makedirs(CAPTURES_DIR, exist_ok=True)


def detect_objects(image_path):
    """
    Run YOLOv8 object detection on captured image and save results as JSON
    
    Args:
        image_path: Path to the captured image file
    
    Returns:
        Number of objects detected, or None if detection disabled/failed
    """
    if not YOLO_ENABLED:
        return None
    
    try:
        from ultralytics import YOLO
        import json
        
        # Load model (cache after first load)
        global yolo_model
        if yolo_model is None:
            yolo_model = YOLO(YOLO_MODEL)
        
        # Run detection
        results = yolo_model(image_path, conf=YOLO_CONFIDENCE, device=YOLO_DEVICE, verbose=False)
        
        # Parse results
        detections = []
        for result in results:
            boxes = result.boxes
            for box in boxes:
                detection = {
                    'class': result.names[int(box.cls[0])],
                    'confidence': float(box.conf[0]),
                    'bbox': {
                        'x1': float(box.xyxy[0][0]),
                        'y1': float(box.xyxy[0][1]),
                        'x2': float(box.xyxy[0][2]),
                        'y2': float(box.xyxy[0][3])
                    }
                }
                detections.append(detection)
        
        # Save JSON
        json_path = image_path.replace('.jpg', '.json')
        with open(json_path, 'w') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'image': os.path.basename(image_path),
                'model': YOLO_MODEL,
                'confidence_threshold': YOLO_CONFIDENCE,
                'detections': detections,
                'count': len(detections)
            }, f, indent=2)
        
        return len(detections)
        
    except Exception as e:
        print(f"Object detection error: {e}")
        return None


def requires_auth(f):
    """Authentication decorator that skips auth for localhost"""
    @wraps(f)
    def decorated(*args, **kwargs):
        # Skip authentication for localhost
        if request.remote_addr in ['127.0.0.1', 'localhost', '::1']:
            return f(*args, **kwargs)
        
        # Check if user is logged in
        if not session.get('authenticated'):
            return redirect(url_for('login'))
        
        return f(*args, **kwargs)
    return decorated


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == USERNAME and password == PASSWORD:
            session['authenticated'] = True
            return redirect(url_for('index'))
        else:
            return render_template('login.html', error='Invalid credentials')
    
    return render_template('login.html')


@app.route('/logout')
def logout():
    """Logout route"""
    session.pop('authenticated', None)
    return redirect(url_for('login'))


@app.route('/')
@requires_auth
def index():
    """Main page"""
    return render_template('index.html')


@app.route('/connection_count')
def connection_count():
    """Return current connection count as JSON"""
    with connection_lock:
        return jsonify({'count': active_connections})


@app.route('/captures_list')
@requires_auth
def captures_list():
    """Return list of captured images"""
    captures = []
    if os.path.exists(CAPTURES_DIR):
        files = sorted(os.listdir(CAPTURES_DIR), reverse=True)
        captures = [f for f in files if f.endswith('.jpg')]
    return jsonify({'captures': captures})


@app.route('/captures/<filename>')
@requires_auth
def serve_capture(filename):
    """Serve a captured image"""
    return send_from_directory(CAPTURES_DIR, filename)


@app.route('/detection/<filename>')
@requires_auth
def get_detection(filename):
    """Get detection JSON data for a capture"""
    json_filename = filename.replace('.jpg', '.json')
    json_path = os.path.join(CAPTURES_DIR, json_filename)
    
    if os.path.exists(json_path):
        import json
        with open(json_path, 'r') as f:
            return jsonify(json.load(f))
    else:
        return jsonify({'detections': [], 'count': 0})


@app.route('/force_capture')
def force_capture():
    """Force capture a single image (no auth required for localhost)"""
    # Only allow from localhost for security
    if request.remote_addr not in ['127.0.0.1', 'localhost', '::1']:
        return jsonify({'error': 'Forbidden'}), 403
    
    global camera
    
    if camera is None:
        return jsonify({'error': 'Camera not initialized'}), 503
    
    try:
        # Capture frame
        frame = camera.capture_array()
        
        # Flip based on configuration
        if CAMERA_FLIP is not None:
            frame = cv2.flip(frame, CAMERA_FLIP)
        
        # Scale down if configured
        if CAPTURE_RESOLUTION_SCALE < 1.0:
            new_width = int(frame.shape[1] * CAPTURE_RESOLUTION_SCALE)
            new_height = int(frame.shape[0] * CAPTURE_RESOLUTION_SCALE)
            frame = cv2.resize(frame, (new_width, new_height), 
                             interpolation=cv2.INTER_AREA)
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("hourly_%Y%m%d_%H%M%S")
        filename = f"{timestamp}.jpg"
        filepath = os.path.join(CAPTURES_DIR, filename)
        
        # Save image
        cv2.imwrite(filepath, frame, [cv2.IMWRITE_JPEG_QUALITY, CAPTURE_QUALITY])
        
        # Get file size for logging
        file_size = os.path.getsize(filepath) / 1024  # KB
        
        return jsonify({
            'success': True,
            'filename': filename,
            'size_kb': round(file_size, 1)
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


def detect_motion(frame):
    """Detect motion in the current frame with peak detection"""
    global previous_frame, last_capture_time
    global motion_warmup_count, motion_tracking_count
    global best_motion_frame, best_motion_area, motion_state
    
    # Convert to grayscale and blur
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (MOTION_BLUR_SIZE, MOTION_BLUR_SIZE), 0)
    
    # If no previous frame, set it and return
    if previous_frame is None:
        previous_frame = gray
        return False
    
    # Calculate difference between frames
    frame_delta = cv2.absdiff(previous_frame, gray)
    thresh = cv2.threshold(frame_delta, MOTION_THRESHOLD, 255, cv2.THRESH_BINARY)[1]
    thresh = cv2.dilate(thresh, None, iterations=MOTION_DILATE_ITERATIONS)
    
    # Find contours
    contours, _ = cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    # Check if motion detected
    motion_detected = False
    max_area = 0
    for contour in contours:
        area = cv2.contourArea(contour)
        if area > MOTION_MIN_AREA:
            motion_detected = True
            max_area = max(max_area, area)
    
    # Update previous frame
    previous_frame = gray
    
    # Check cooldown period
    current_time = time.time()
    if (current_time - last_capture_time) < MOTION_COOLDOWN:
        # Still in cooldown, reset state
        if motion_state != "idle":
            motion_state = "idle"
            motion_warmup_count = 0
            motion_tracking_count = 0
            best_motion_frame = None
            best_motion_area = 0
        return False
    
    # Peak motion detection logic
    if MOTION_USE_PEAK_DETECTION:
        if motion_detected:
            if motion_state == "idle":
                # Start warming up
                motion_state = "warming_up"
                motion_warmup_count = 1
                if DEBUG_MODE:
                    print(f"Motion warmup started (1/{MOTION_WARMUP_FRAMES})")
            
            elif motion_state == "warming_up":
                motion_warmup_count += 1
                if DEBUG_MODE and motion_warmup_count % 5 == 0:
                    print(f"Motion warmup: {motion_warmup_count}/{MOTION_WARMUP_FRAMES}")
                
                if motion_warmup_count >= MOTION_WARMUP_FRAMES:
                    # Warmup complete, start tracking
                    motion_state = "tracking"
                    motion_tracking_count = 0
                    best_motion_frame = frame.copy()
                    best_motion_area = max_area
                    if DEBUG_MODE:
                        print(f"Warmup complete! Tracking peak motion for {MOTION_TRACKING_FRAMES} frames...")
            
            elif motion_state == "tracking":
                motion_tracking_count += 1
                
                # Update best frame if this one has more motion
                if max_area > best_motion_area:
                    best_motion_frame = frame.copy()
                    best_motion_area = max_area
                    if DEBUG_MODE:
                        print(f"New peak motion: {max_area:.0f}px (frame {motion_tracking_count}/{MOTION_TRACKING_FRAMES})")
                
                # Check if tracking period is complete
                if motion_tracking_count >= MOTION_TRACKING_FRAMES:
                    # Save the best frame
                    frame_to_save = best_motion_frame
                    
                    # Scale down if configured
                    if CAPTURE_RESOLUTION_SCALE < 1.0:
                        new_width = int(frame_to_save.shape[1] * CAPTURE_RESOLUTION_SCALE)
                        new_height = int(frame_to_save.shape[0] * CAPTURE_RESOLUTION_SCALE)
                        frame_to_save = cv2.resize(frame_to_save, (new_width, new_height), 
                                                   interpolation=cv2.INTER_AREA)
                    
                    timestamp = datetime.now().strftime(CAPTURE_FILENAME_FORMAT)
                    filename = timestamp if timestamp.endswith('.jpg') else f'{timestamp}.jpg'
                    filepath = os.path.join(CAPTURES_DIR, filename)
                    cv2.imwrite(filepath, frame_to_save, [cv2.IMWRITE_JPEG_QUALITY, CAPTURE_QUALITY])
                    last_capture_time = current_time
                    
                    # Run object detection
                    object_count = detect_objects(filepath)
                    
                    if DEBUG_MODE:
                        file_size = os.path.getsize(filepath) / 1024  # KB
                        obj_msg = f", Objects: {object_count}" if object_count is not None else ""
                        print(f"Peak motion captured! Area: {best_motion_area:.0f}px, "
                              f"Size: {file_size:.1f}KB{obj_msg}, Saved: {filename}")
                    else:
                        obj_msg = f" ({object_count} objects)" if object_count is not None else ""
                        print(f"Peak motion captured! Area: {best_motion_area:.0f}px{obj_msg}, Saved: {filename}")
                    
                    # Reset state
                    motion_state = "idle"
                    motion_warmup_count = 0
                    motion_tracking_count = 0
                    best_motion_frame = None
                    best_motion_area = 0
                    return True
        
        else:
            # No motion detected, reset if we were warming up or tracking
            if motion_state != "idle":
                if DEBUG_MODE:
                    print(f"Motion lost during {motion_state}, resetting...")
                motion_state = "idle"
                motion_warmup_count = 0
                motion_tracking_count = 0
                best_motion_frame = None
                best_motion_area = 0
    
    else:
        # Simple mode: capture after warmup only
        if motion_detected:
            if motion_warmup_count < MOTION_WARMUP_FRAMES:
                motion_warmup_count += 1
            else:
                # Warmup complete, capture immediately
                frame_to_save = frame
                
                # Scale down if configured
                if CAPTURE_RESOLUTION_SCALE < 1.0:
                    new_width = int(frame_to_save.shape[1] * CAPTURE_RESOLUTION_SCALE)
                    new_height = int(frame_to_save.shape[0] * CAPTURE_RESOLUTION_SCALE)
                    frame_to_save = cv2.resize(frame_to_save, (new_width, new_height), 
                                               interpolation=cv2.INTER_AREA)
                
                timestamp = datetime.now().strftime(CAPTURE_FILENAME_FORMAT)
                filename = timestamp if timestamp.endswith('.jpg') else f'{timestamp}.jpg'
                filepath = os.path.join(CAPTURES_DIR, filename)
                cv2.imwrite(filepath, frame_to_save, [cv2.IMWRITE_JPEG_QUALITY, CAPTURE_QUALITY])
                last_capture_time = current_time
                
                # Run object detection
                object_count = detect_objects(filepath)
                
                if DEBUG_MODE:
                    file_size = os.path.getsize(filepath) / 1024  # KB
                    obj_msg = f", Objects: {object_count}" if object_count is not None else ""
                    print(f"Motion captured after warmup! Area: {max_area:.0f}px, "
                          f"Size: {file_size:.1f}KB{obj_msg}, Saved: {filename}")
                else:
                    obj_msg = f" ({object_count} objects)" if object_count is not None else ""
                    print(f"Motion detected{obj_msg}! Saved: {filename}")
                
                motion_warmup_count = 0
                return True
        else:
            motion_warmup_count = 0
    
    return False


def init_camera():
    """Initialize camera at startup"""
    global camera
    if camera is None:
        print("Initializing camera...")
        camera = Picamera2()
        config = camera.create_video_configuration(
            main={"size": (CAMERA_WIDTH, CAMERA_HEIGHT), "format": CAMERA_FORMAT}
        )
        camera.configure(config)
        camera.start()
        time.sleep(2)  # Camera warm-up
        print("Camera initialized successfully")


def generate_frames():
    """Generate frames for MJPEG streaming with compression"""
    global camera, active_connections
    
    # Initialize camera if not already done
    if camera is None:
        init_camera()
    
    # Increment connection counter
    with connection_lock:
        active_connections += 1
    
    # Calculate frame delay for FPS limiting
    frame_delay = 1.0 / STREAM_MAX_FPS if STREAM_MAX_FPS > 0 else 0
    last_frame_time = 0
    
    try:
        while True:
            # Frame rate limiting
            if frame_delay > 0:
                current_time = time.time()
                elapsed = current_time - last_frame_time
                if elapsed < frame_delay:
                    time.sleep(frame_delay - elapsed)
                last_frame_time = time.time()
            
            # Capture frame
            frame = camera.capture_array()
            
            # Flip based on configuration
            if CAMERA_FLIP is not None:
                frame = cv2.flip(frame, CAMERA_FLIP)
            
            # Detect motion (use full resolution for better detection)
            detect_motion(frame.copy())
            
            # Scale down for streaming if configured
            stream_frame = frame
            if STREAM_RESOLUTION_SCALE < 1.0:
                new_width = int(frame.shape[1] * STREAM_RESOLUTION_SCALE)
                new_height = int(frame.shape[0] * STREAM_RESOLUTION_SCALE)
                stream_frame = cv2.resize(frame, (new_width, new_height), 
                                         interpolation=cv2.INTER_AREA)
            
            # Encode frame as JPEG with quality setting
            encode_params = [cv2.IMWRITE_JPEG_QUALITY, STREAM_JPEG_QUALITY]
            ret, buffer = cv2.imencode('.jpg', stream_frame, encode_params)
            if not ret:
                continue
            
            frame_bytes = buffer.tobytes()
            
            # Yield frame in MJPEG format
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    
    finally:
        # Decrement connection counter when client disconnects
        with connection_lock:
            active_connections -= 1


@app.route('/video_feed')
@requires_auth
def video_feed():
    """MJPEG streaming endpoint"""
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


if __name__ == '__main__':
    # Run with HTTPS
    print(f"Starting Camera Streaming App...")
    print(f"Server: https://{HOST}:{PORT}")
    print(f"\n=== Camera Settings ===")
    print(f"Resolution: {CAMERA_WIDTH}x{CAMERA_HEIGHT}")
    print(f"Flip: {CAMERA_FLIP}")
    print(f"\n=== Stream Compression ===")
    print(f"JPEG Quality: {STREAM_JPEG_QUALITY}%")
    print(f"Resolution Scale: {STREAM_RESOLUTION_SCALE:.0%} ({int(CAMERA_WIDTH*STREAM_RESOLUTION_SCALE)}x{int(CAMERA_HEIGHT*STREAM_RESOLUTION_SCALE)})")
    print(f"Max FPS: {STREAM_MAX_FPS}")
    print(f"\n=== Capture Settings ===")
    print(f"JPEG Quality: {CAPTURE_QUALITY}%")
    print(f"Resolution Scale: {CAPTURE_RESOLUTION_SCALE:.0%}")
    print(f"\n=== Motion Detection ===")
    print(f"Sensitivity: Threshold={MOTION_THRESHOLD}, Min Area={MOTION_MIN_AREA}")
    print(f"Cooldown: {MOTION_COOLDOWN}s")
    if MOTION_USE_PEAK_DETECTION:
        print(f"Peak Detection: Warmup={MOTION_WARMUP_FRAMES} frames, Tracking={MOTION_TRACKING_FRAMES} frames")
    else:
        print(f"Simple Detection: Warmup={MOTION_WARMUP_FRAMES} frames")
    print(f"\nDebug Mode: {DEBUG_MODE}")
    print(f"=" * 40)
    
    # Initialize camera at startup
    init_camera()
    
    app.run(
        host=HOST,
        port=PORT,
        ssl_context=(SSL_CERT, SSL_KEY),
        debug=FLASK_DEBUG,
        threaded=True
    )

