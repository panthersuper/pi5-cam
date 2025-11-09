#!/bin/bash
# Camera Streaming Service Health Check Script
# This script checks if the app is responding and restarts it if hung

LOG_FILE="/home/pwz/Documents/camera/logs/health-check.log"
MAX_LOG_LINES=1000

# Function to log with timestamp
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> "$LOG_FILE"
    
    # Keep log file from growing too large
    if [ -f "$LOG_FILE" ]; then
        local line_count=$(wc -l < "$LOG_FILE")
        if [ "$line_count" -gt "$MAX_LOG_LINES" ]; then
            tail -n 500 "$LOG_FILE" > "$LOG_FILE.tmp"
            mv "$LOG_FILE.tmp" "$LOG_FILE"
        fi
    fi
}

# Test if the app is responding
# Using connection_count endpoint as it's simple and doesn't require auth from localhost
RESPONSE=$(curl -k --max-time 5 --silent --show-error https://localhost:5000/connection_count 2>&1)
EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    # Check if response contains valid JSON with "count" field
    if echo "$RESPONSE" | grep -q '"count"'; then
        log_message "✓ Health check passed - App is responding normally"
        exit 0
    else
        log_message "✗ Health check failed - Invalid response: $RESPONSE"
        log_message "⟳ Restarting service due to invalid response..."
        sudo systemctl restart camera-stream.service
        exit 1
    fi
else
    # Connection failed or timed out
    log_message "✗ Health check failed - curl exit code: $EXIT_CODE, error: $RESPONSE"
    log_message "⟳ Restarting service due to connection failure..."
    sudo systemctl restart camera-stream.service
    exit 1
fi

