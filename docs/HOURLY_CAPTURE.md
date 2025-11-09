# Hourly Camera Capture

This feature captures one image from the camera every hour, forever, with automatic recovery from crashes or hangs.

## How It Works

1. **Systemd Timer**: Runs every hour on the hour (00:00, 01:00, 02:00, etc.)
2. **API-Based Capture**: Calls the Flask app's `/force_capture` endpoint (no camera conflicts)
3. **Automatic Recovery**: 
   - Detects if Flask app is hung or crashed
   - Automatically restarts the `camera-stream.service` if needed
   - Retries the capture after restart
4. **Resilience**: Continues capturing even if previous attempts failed

## Installation

```bash
./scripts/install-hourly-capture.sh
```

This will:
- Install a sudoers rule (allows restarting camera service without password)
- Install systemd service and timer files
- Enable and start the timer

## Usage

### Check Timer Status
```bash
sudo systemctl status capture-hourly.timer
```

### See When Next Capture Will Run
```bash
sudo systemctl list-timers | grep capture
```

### View Capture Logs
```bash
tail -f /home/pwz/Documents/camera/logs/hourly-capture.log
```

### Start/Stop/Restart Timer
```bash
sudo systemctl start capture-hourly.timer
sudo systemctl stop capture-hourly.timer
sudo systemctl restart capture-hourly.timer
```

### Disable Timer (Prevent Auto-Start on Boot)
```bash
sudo systemctl disable capture-hourly.timer
```

### Re-Enable Timer (Auto-Start on Boot)
```bash
sudo systemctl enable capture-hourly.timer
```

### Test Capture Manually
```bash
/home/pwz/Documents/camera/venv/bin/python3 /home/pwz/Documents/camera/scripts/capture-hourly.py
```

## Captured Images

Images are saved to `/home/pwz/Documents/camera/captures/` with filenames like:
- `hourly_20251104_170000.jpg`
- `hourly_20251104_180000.jpg`
- etc.

The naming format is: `hourly_YYYYMMDD_HHMMSS.jpg`

## Recovery Logic

The capture script follows this logic:

1. **Try to capture via Flask API** (10-second timeout)
   - If successful ✓ Done!
   - If failed → Continue to step 2

2. **Check if `camera-stream.service` is active**
   - If not active → Restart service, retry capture
   - If active but not responding → Assume hung, restart service, retry capture

3. **After restart, retry capture**
   - If successful ✓ Done!
   - If still failed → Log error, exit (will try again next hour)

## Files

- `scripts/capture-hourly.py` - Python script that triggers the capture
- `services/capture-hourly.service` - Systemd oneshot service
- `services/capture-hourly.timer` - Systemd timer (runs every hour)
- `config/camera-capture-sudoers` - Sudoers rule for passwordless restart
- `scripts/install-hourly-capture.sh` - Installation script
- `logs/hourly-capture.log` - Log file for captures and errors

## Uninstallation

If you want to remove the hourly capture feature:

```bash
sudo systemctl stop capture-hourly.timer
sudo systemctl disable capture-hourly.timer
sudo rm /etc/systemd/system/capture-hourly.timer
sudo rm /etc/systemd/system/capture-hourly.service
sudo rm /etc/sudoers.d/camera-capture
sudo systemctl daemon-reload
```

## Troubleshooting

### Timer not running
```bash
sudo systemctl start capture-hourly.timer
sudo systemctl enable capture-hourly.timer
```

### Captures failing
Check the logs:
```bash
tail -50 /home/pwz/Documents/camera/logs/hourly-capture.log
```

Check Flask app status:
```bash
sudo systemctl status camera-stream.service
tail -50 /home/pwz/Documents/camera/logs/app.log
```

### Manual test
Run the capture script manually to see detailed output:
```bash
/home/pwz/Documents/camera/venv/bin/python3 /home/pwz/Documents/camera/scripts/capture-hourly.py
```

### Permissions issues
Make sure the sudoers rule is installed correctly:
```bash
sudo cat /etc/sudoers.d/camera-capture
```

Should contain:
```
pwz ALL=(ALL) NOPASSWD: /bin/systemctl restart camera-stream.service
```

