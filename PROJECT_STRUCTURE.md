# Camera Project Structure

This document describes the organization of files in the camera project.

## Directory Structure

```
/home/pwz/Documents/camera/
├── app.py                      # Main Flask application
├── constants.py                # Configuration constants
├── requirements.txt            # Python dependencies
├── PROJECT_STRUCTURE.md        # This file
│
├── captures/                   # Captured images (motion + hourly)
│   ├── motion_*.jpg           # Motion-detected captures
│   └── hourly_*.jpg           # Hourly scheduled captures
│
├── config/                     # Configuration files
│   └── camera-capture-sudoers # Sudoers rule for service restart
│
├── docs/                       # Documentation
│   ├── README.md              # Main project documentation
│   └── HOURLY_CAPTURE.md      # Hourly capture feature docs
│
├── logs/                       # Log files
│   ├── app.log                # Main Flask app logs
│   ├── health-check.log       # Health check logs
│   └── hourly-capture.log     # Hourly capture logs
│
├── scripts/                    # Utility scripts
│   ├── capture-hourly.py      # Hourly capture script
│   ├── health-check.sh        # Health monitoring script
│   ├── install-hourly-capture.sh  # Hourly capture installer
│   └── service-control.sh     # Service management utility
│
├── services/                   # Systemd service files
│   ├── camera-stream.service  # Main Flask app service
│   ├── camera-health.service  # Health check service
│   ├── camera-health.timer    # Health check timer
│   ├── capture-hourly.service # Hourly capture service
│   └── capture-hourly.timer   # Hourly capture timer
│
├── static/                     # Web static files
│   └── style.css              # Web UI styles
│
├── templates/                  # Flask templates
│   ├── index.html             # Main UI page
│   └── login.html             # Login page
│
└── venv/                       # Python virtual environment
    └── ...
```

## File Categories

### Core Application
- **app.py** - Main Flask web application with camera streaming and motion detection
- **constants.py** - All configuration settings (camera, network, motion detection, etc.)
- **requirements.txt** - Python package dependencies

### Services (systemd)
All systemd service and timer files for system integration:
- Camera streaming service (main app)
- Health monitoring (checks if app is hung, auto-restarts)
- Hourly capture (captures image every hour)

### Scripts
Utility scripts for various tasks:
- Health checking
- Hourly image capture
- Installation helpers
- Service control

### Configuration
System configuration files:
- Sudoers rules for passwordless service management

### Logs
All application and service logs:
- Main app output
- Health check results
- Hourly capture results

### Documentation
User-facing documentation:
- Main README with setup and usage
- Feature-specific docs (hourly capture)
- This structure document

### Data
- **captures/** - All captured images from motion detection and hourly captures

### Web Assets
- **static/** - CSS, JavaScript, images for web UI
- **templates/** - HTML templates for Flask

## Quick Access Commands

### View Logs
```bash
# Main app logs
tail -f logs/app.log

# Health check logs
tail -f logs/health-check.log

# Hourly capture logs
tail -f logs/hourly-capture.log
```

### Run Scripts
```bash
# Control the main service
./scripts/service-control.sh status

# Install hourly capture
./scripts/install-hourly-capture.sh

# Manual health check
./scripts/health-check.sh

# Manual hourly capture
./venv/bin/python3 ./scripts/capture-hourly.py
```

### Service Management
```bash
# Main app
sudo systemctl status camera-stream.service

# Health monitoring
sudo systemctl status camera-health.timer

# Hourly capture
sudo systemctl status capture-hourly.timer
```

## Installation Notes

When installing services, the systemd files in `services/` are copied to `/etc/systemd/system/` and the paths in those files point back to this project directory structure.

## Adding New Features

When adding new features:
1. Scripts go in `scripts/`
2. Systemd files go in `services/`
3. Logs go in `logs/`
4. Config files go in `config/`
5. Documentation goes in `docs/`
6. Update this document to reflect changes

