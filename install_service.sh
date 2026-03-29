#!/bin/bash

# Get the absolute path to this script's directory
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# 1. Create virtual environment if it doesn't exist
if [ ! -d "$DIR/venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv "$DIR/venv"
fi

# 2. Install/Update requirements
echo "Installing/Updating requirements..."
"$DIR/venv/bin/pip" install -r "$DIR/requirements.txt"

# 3. Generate the service file dynamically with the correct absolute paths
cat > tt-lcd.service <<EOF
[Unit]
Description=Thermaltake AIO Segment LCD Controller
After=network.target

[Service]
Type=simple
WorkingDirectory=$DIR
# Load environment variables from .env if it exists
EnvironmentFile=-$DIR/.env
ExecStart="$DIR/venv/bin/python" main.py
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
EOF

# 4. Ensure user systemd directory exists
mkdir -p ~/.config/systemd/user/

# 5. Copy the service file
cp tt-lcd.service ~/.config/systemd/user/

# 6. Reload systemd user daemon
systemctl --user daemon-reload

# 7. Enable and start the service
systemctl --user enable tt-lcd.service --now

echo "============================================="
echo " TT LCD Service installed and started!       "
echo " Location: $DIR"
echo "============================================="
echo "Check status: systemctl --user status tt-lcd.service"
echo "Check logs: journalctl --user -u tt-lcd.service -f"
