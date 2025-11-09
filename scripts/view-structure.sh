#!/bin/bash
# Display the project directory structure

echo "Camera Project Structure"
echo "========================"
echo ""

cd "$(dirname "$0")/.."

tree -L 2 -I 'venv|__pycache__|*.pyc' --dirsfirst 2>/dev/null || \
    find . -type d \( -name venv -o -name __pycache__ \) -prune -o -print | \
    sed 's|^\./||' | sort | sed 's|^|  |'

echo ""
echo "For detailed documentation, see:"
echo "  - PROJECT_STRUCTURE.md (overall organization)"
echo "  - docs/README.md (main documentation)"
echo "  - docs/HOURLY_CAPTURE.md (hourly capture feature)"

