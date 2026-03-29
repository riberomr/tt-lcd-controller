# Thermaltake AIO Segment LCD Controller (Linux)

A lightweight Linux driver and Python bridge for Thermaltake AIO segment LCD displays. This script reverse engineers the USB protocol used by the native Windows application to communicate with the LCD screen, allowing it to natively run on Linux with minimal resource usage (~1% CPU, 30MB RAM).

## Features
- Reads hardware CPU temperatures via `psutil` natively (`k10temp` for AMD Ryzen, etc).
- Reads GPU temp and utilization via `pynvml` (NVIDIA) or standard Linux sensors.
- Grabs Gigabyte / `it8686` specific fan and pump RPMs.
- Syncs system time and date for the internal LCD clock.
- Designed with extreme hardware polling efficiency (5Hz screen refresh, 1Hz sensor polling).
- Runs entirely in the background as a `systemd` user service.

## Requirements
You must have Python 3 and a `venv` created to run this. The program expects a virtual environment named `venv` in the program's root directory.

```bash
python3 -m venv venv
source venv/bin/activate
pip install pyusb psutil
# Optional: pip install pynvml (for NVIDIA GPU monitoring)
```

## Installation
Ensure your virtual environment is properly configured, and then run the installer script:
```bash
chmod +x install_service.sh
./install_service.sh
```

This will automatically create a dynamic `systemd` user service configured to your specific user path, meaning you can place this repository anywhere in your home folder. The service automatically starts up upon login.

## Commands & Status
Once installed, you can monitor the service with standard systemctl user commands:
- **Status:** `systemctl --user status tt-lcd.service`
- **Follow Logs:** `journalctl --user -u tt-lcd.service -f`
- **Restart:** `systemctl --user restart tt-lcd.service`
- **Stop:** `systemctl --user stop tt-lcd.service`

## Architecture
- `main.py`: The entry point and main polling loop managing reconnects.
- `sensor_tracker.py`: Interfaces with Linux kernel `hwmon` via `psutil` and implements sensor caching.
- `lcd_controller.py`: Sends bulk interrupts directly to the Thermaltake LCD via `pyusb` without kernel drivers.
