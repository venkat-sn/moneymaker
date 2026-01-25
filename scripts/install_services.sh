#!/bin/bash
#
# Install PassiveFlow AI Trader systemd services
#

set -e

echo "Installing PassiveFlow AI Trader systemd services..."

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Copy service files to systemd
echo "Copying service files to /etc/systemd/system/..."
sudo cp "$PROJECT_ROOT/systemd/passiveflow-backend.service" /etc/systemd/system/
sudo cp "$PROJECT_ROOT/systemd/passiveflow-frontend.service" /etc/systemd/system/

# Reload systemd
echo "Reloading systemd daemon..."
sudo systemctl daemon-reload

# Enable services to start on boot
echo "Enabling services..."
sudo systemctl enable passiveflow-backend.service
sudo systemctl enable passiveflow-frontend.service

echo ""
echo "✅ Services installed successfully!"
echo ""
echo "Commands:"
echo "  Start services:   sudo systemctl start passiveflow-backend passiveflow-frontend"
echo "  Stop services:    sudo systemctl stop passiveflow-backend passiveflow-frontend"
echo "  Check status:     sudo systemctl status passiveflow-backend passiveflow-frontend"
echo "  View logs:        sudo journalctl -u passiveflow-backend -f"
echo "  Web dashboard:    http://localhost:5000"
echo ""
