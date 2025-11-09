#!/usr/bin/env python3
"""
Hourly image capture script
Triggers a forced capture via the Flask app's API endpoint.
Designed to be resilient to app hangs and crashes.
"""

import sys
import os
import subprocess
import time
import urllib.request
import urllib.error
import json

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import configuration
from constants import HOST, PORT

def check_service_active():
    """Check if camera-stream.service is active"""
    try:
        result = subprocess.run(
            ['systemctl', 'is-active', 'camera-stream.service'],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.stdout.strip() == 'active'
    except Exception as e:
        print(f"Warning: Could not check service status: {e}", file=sys.stderr)
        return False

def restart_service():
    """Restart the camera-stream.service"""
    try:
        print("Attempting to restart camera-stream.service...")
        result = subprocess.run(
            ['sudo', 'systemctl', 'restart', 'camera-stream.service'],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            print("Service restarted successfully")
            # Wait for service to come up
            time.sleep(5)
            return True
        else:
            print(f"Failed to restart service: {result.stderr}", file=sys.stderr)
            return False
    except Exception as e:
        print(f"ERROR: Could not restart service: {e}", file=sys.stderr)
        return False

def trigger_capture(timeout=10):
    """Trigger a capture via the Flask app API"""
    try:
        # Use HTTPS and localhost to bypass auth
        url = f'https://127.0.0.1:{PORT}/force_capture'
        
        # Create SSL context that doesn't verify certificates (self-signed)
        import ssl
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        
        # Make request with timeout
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as response:
            data = json.loads(response.read().decode())
            
            if data.get('success'):
                filename = data.get('filename', 'unknown')
                size_kb = data.get('size_kb', 0)
                print(f"Hourly capture saved: {filename} ({size_kb}KB)")
                return True
            else:
                error = data.get('error', 'Unknown error')
                print(f"ERROR: Capture failed: {error}", file=sys.stderr)
                return False
                
    except urllib.error.URLError as e:
        print(f"ERROR: Could not connect to Flask app: {e}", file=sys.stderr)
        return False
    except Exception as e:
        print(f"ERROR: Failed to trigger capture: {e}", file=sys.stderr)
        return False

def main():
    """Main capture routine with retry logic"""
    print(f"=== Hourly Capture {time.strftime('%Y-%m-%d %H:%M:%S')} ===")
    
    # Try to capture via API
    print("Attempting capture via Flask app API...")
    success = trigger_capture(timeout=10)
    
    if success:
        return 0
    
    # If that failed, check if service is running
    print("Initial capture failed. Checking service status...")
    if not check_service_active():
        print("Service is not active. Attempting restart...")
        if restart_service():
            # Try capture again after restart
            print("Retrying capture after service restart...")
            success = trigger_capture(timeout=10)
            if success:
                return 0
            else:
                print("ERROR: Capture failed even after service restart", file=sys.stderr)
                return 1
        else:
            print("ERROR: Could not restart service", file=sys.stderr)
            return 1
    else:
        # Service is active but not responding - might be hung
        print("Service appears active but not responding. May be hung.")
        print("Attempting service restart...")
        if restart_service():
            print("Retrying capture after service restart...")
            success = trigger_capture(timeout=10)
            if success:
                return 0
            else:
                print("ERROR: Capture failed even after service restart", file=sys.stderr)
                return 1
        else:
            print("ERROR: Could not restart service", file=sys.stderr)
            return 1

if __name__ == '__main__':
    sys.exit(main())

