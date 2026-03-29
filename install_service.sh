#!/bin/bash

# Get the absolute path to this script's directory
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Generate the service file dynamically with the correct absolute paths
cat > tt-lcd.service <<EOF
[Unit]
Description=Thermaltake AIO Segment LCD Controller
After=network.target

[Service]
Type=simple
WorkingDirectory=$DIR
ExecStart="$DIR/venv/bin/python" main.py
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
EOF

# Ensure user systemd directory exists
mkdir -p ~/.config/systemd/user/

# Copy the service file
cp tt-lcd.service ~/.config/systemd/user/

# Reload systemd user daemon
systemctl --user daemon-reload

# Enable and start the service
systemctl --user enable tt-lcd.service --now

echo "============================================="
echo " TT LCD Service installed and started!       "
echo " Location: $DIR"
echo "============================================="
echo "Check status: systemctl --user status tt-lcd.service"
echo "Check logs: journalctl --user -u tt-lcd.service -f"
