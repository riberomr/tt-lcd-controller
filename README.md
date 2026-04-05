# Thermaltake LA240-S ARGB Sync AIO Liquid Cooler LCD Controller (Linux)

> [!CAUTION]
> **DISCLAIMER:** This project is an unofficial, community-made tool. It is not affiliated with, authorized, maintained, sponsored, or endorsed by Thermaltake or any of its affiliates. Use it at your own risk.

A lightweight Linux driver and Python bridge for Thermaltake LA240-S ARGB Sync AIO Liquid Cooler LCD Controller. This script reverse engineers the USB protocol used by the native Windows application to communicate with the LCD screen, allowing it to natively run on Linux with minimal resource usage (~1% CPU, 30MB RAM).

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

## Special Hardware Configuration (IT87 Driver)

This project includes a helper script (`load_it87.sh`) specifically designed to load the `it87` driver with the `ignore_resource_conflict=1` parameter. This is necessary for some Gigabyte motherboards (like the AORUS B450 series) to report fan RPM correctly in Linux.

### Setting up the IT87 Driver

If you haven't already, you must clone and build the `it87` driver in the project root:

1. **Clone the driver repository:**
   ```bash
   git clone https://github.com/groeck/it87.git
   ```
2. **Build the driver:**
   ```bash
   cd it87
   make
   cd ..
   ```
3. **Verify permissions:**
   Ensure `load_it87.sh` is executable:
   ```bash
   chmod +x load_it87.sh
   ```

### Enabling the IT87 Helper

By default, the script attempts to detect if you are running on an AORUS B450 motherboard. You can explicitly enable or disable this behavior using the `TT_LOAD_IT87` environment variable in your `.env` file:

- `export TT_LOAD_IT87=true`: Force the helper to run.
- `export TT_LOAD_IT87=false`: Disable the helper (default for non-AORUS B450 boards).

If you have a different motherboard that requires special drivers, you should modify `load_it87.sh` and the recruitment logic in `sensor_tracker.py`.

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
