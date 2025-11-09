#!/bin/bash
# Installation script for hourly camera capture service

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SERVICE_FILE="$PROJECT_ROOT/services/capture-hourly.service"
TIMER_FILE="$PROJECT_ROOT/services/capture-hourly.timer"
SUDOERS_FILE="$PROJECT_ROOT/config/camera-capture-sudoers"

echo "Installing hourly camera capture service..."
echo "==========================================="
echo ""

# Check if running as root
if [ "$EUID" -eq 0 ]; then
    echo "Please do not run this script as root or with sudo."
    echo "It will ask for sudo password when needed."
    exit 1
fi

# Install sudoers rule for service restart
echo "1. Installing sudoers rule (allows restart without password)..."
sudo cp "$SUDOERS_FILE" /etc/sudoers.d/camera-capture
sudo chmod 0440 /etc/sudoers.d/camera-capture
sudo chown root:root /etc/sudoers.d/camera-capture

# Copy service files to systemd directory
echo "2. Copying systemd files..."
sudo cp "$SERVICE_FILE" /etc/systemd/system/
sudo cp "$TIMER_FILE" /etc/systemd/system/

# Reload systemd to recognize new services
echo "3. Reloading systemd daemon..."
sudo systemctl daemon-reload

# Enable and start the timer
echo "4. Enabling and starting the timer..."
sudo systemctl enable $TIMER_FILE
sudo systemctl start $TIMER_FILE

echo ""
echo "==========================================="
echo "Installation complete!"
echo ""
echo "The hourly capture timer is now running."
echo "It will capture one image every hour."
echo ""
echo "Features:"
echo "  - Captures via Flask app API (no camera conflicts)"
echo "  - Detects if Flask app is hung or crashed"
echo "  - Automatically restarts Flask app if needed"
echo "  - Retries capture after restart"
echo ""
echo "Useful commands:"
echo "  sudo systemctl status $TIMER_FILE       # Check timer status"
echo "  sudo systemctl list-timers              # See when next capture will run"
echo "  sudo systemctl stop capture-hourly.timer         # Stop the timer"
echo "  sudo systemctl start capture-hourly.timer        # Start the timer"
echo "  tail -f $PROJECT_ROOT/logs/hourly-capture.log  # View capture logs"
echo ""
echo "To test the capture manually:"
echo "  $PROJECT_ROOT/venv/bin/python3 $PROJECT_ROOT/scripts/capture-hourly.py"
echo ""

