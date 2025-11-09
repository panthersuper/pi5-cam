#!/bin/bash
# Camera Streaming Service Control Script

SERVICE_NAME="camera-stream.service"

show_status() {
    echo "=== Camera Streaming Service Status ==="
    sudo systemctl status $SERVICE_NAME --no-pager
}

start_service() {
    echo "Starting camera streaming service..."
    sudo systemctl start $SERVICE_NAME
    sleep 2
    show_status
}

stop_service() {
    echo "Stopping camera streaming service..."
    sudo systemctl stop $SERVICE_NAME
    echo "Service stopped."
}

restart_service() {
    echo "Restarting camera streaming service..."
    sudo systemctl restart $SERVICE_NAME
    sleep 2
    show_status
}

enable_service() {
    echo "Enabling service to start on boot..."
    sudo systemctl enable $SERVICE_NAME
    echo "Service enabled."
}

disable_service() {
    echo "Disabling service from starting on boot..."
    sudo systemctl disable $SERVICE_NAME
    echo "Service disabled."
}

view_logs() {
    echo "=== Recent Logs (last 50 lines) ==="
    tail -50 /home/pwz/Documents/camera/logs/app.log
}

follow_logs() {
    echo "=== Following logs (Ctrl+C to stop) ==="
    tail -f /home/pwz/Documents/camera/logs/app.log
}

health_status() {
    echo "=== Health Monitoring Status ==="
    sudo systemctl status camera-health.timer --no-pager
    echo ""
    echo "=== Next Health Check ==="
    systemctl list-timers camera-health.timer --no-pager
}

health_logs() {
    echo "=== Health Check Logs (last 30 lines) ==="
    if [ -f /home/pwz/Documents/camera/logs/health-check.log ]; then
        tail -30 /home/pwz/Documents/camera/logs/health-check.log
    else
        echo "No health check logs yet. Health checks run every 2 minutes."
    fi
}

run_health_check() {
    echo "=== Running Manual Health Check ==="
    /home/pwz/Documents/camera/scripts/health-check.sh
    echo ""
    echo "=== Result ==="
    tail -1 /home/pwz/Documents/camera/logs/health-check.log
}

show_help() {
    cat << EOF
Camera Streaming Service Control

Usage: $0 <command>

Commands:
    start       - Start the service
    stop        - Stop the service
    restart     - Restart the service
    status      - Show service status
    enable      - Enable service to start on boot
    disable     - Disable service from starting on boot
    logs        - View recent logs (last 50 lines)
    follow      - Follow logs in real-time
    health      - Show health monitoring status
    healthlogs  - View health check logs
    healthcheck - Run manual health check now
    help        - Show this help message

Examples:
    $0 start
    $0 status
    $0 logs
    $0 restart

Service Details:
    Name: $SERVICE_NAME
    Log file: /home/pwz/Documents/camera/logs/app.log
    Health check: Every 2 minutes (auto-restarts if hung)
    Config: /home/pwz/Documents/camera/constants.py

EOF
}

case "$1" in
    start)
        start_service
        ;;
    stop)
        stop_service
        ;;
    restart)
        restart_service
        ;;
    status)
        show_status
        ;;
    enable)
        enable_service
        ;;
    disable)
        disable_service
        ;;
    logs)
        view_logs
        ;;
    follow)
        follow_logs
        ;;
    health)
        health_status
        ;;
    healthlogs)
        health_logs
        ;;
    healthcheck)
        run_health_check
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        echo "Error: Unknown command '$1'"
        echo ""
        show_help
        exit 1
        ;;
esac

