#!/bin/bash

# Exit on error
set -e

echo "Checking system dependencies..."
errors=0

# List of commands to check
dependencies=("git" "docker" "python3")

for cmd in "${dependencies[@]}"; do
    if command -v "$cmd" >/dev/null 2>&1; then
        version=$($cmd --version | head -n 1)
        echo "[OK] $cmd found: $version"
    else
        echo "[ERROR] $cmd is not installed."
        errors=$((errors + 1))
    fi
done

if [ "$errors" -ne 0 ]; then
    echo ""
    echo "System check failed. Please install the missing dependencies."
    exit 1
else
    echo ""
    echo "All dependencies are present. System is ready for Leios/Musashi development."
    exit 0
fi
