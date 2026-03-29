import time
import psutil
import datetime
import logging
import subprocess
import os

# Optional NVIDIA support
try:
    import pynvml
    pynvml.nvmlInit()
    NVIDIA_SUPPORT = True
except Exception as e:
    NVIDIA_SUPPORT = False
    logging.warning(f"pynvml not available or no NVIDIA GPU found: {e}. Falling back to basic methods.")

class SensorTracker:
    def __init__(self):
        # Ensure driver is loaded for specific hardware
        self.maybe_load_it87_driver()
        
        # We need to call cpu_percent once to initialize it
        psutil.cpu_percent()
        self.last_update = 0
        self.cached_stats = {}

    def maybe_load_it87_driver(self):
        """Attempts to load the it87 driver if the motherboard is an AORUS B450 ELITE or if forced via env var."""
        try:
            # Check environment variable first for explicit control
            force_load = os.environ.get('TT_LOAD_IT87', 'false').lower() == 'true'
            
            board_name = ""
            board_path = "/sys/devices/virtual/dmi/id/board_name"
            if os.path.exists(board_path):
                with open(board_path, 'r') as f:
                    board_name = f.read().strip().upper()
            
            # Load if forced OR if it's the specific known hardware
            is_specific_hardware = "AORUS" in board_name and "B450" in board_name
            
            if force_load or is_specific_hardware:
                if force_load:
                    logging.info("TT_LOAD_IT87 is enabled. Checking it87 driver...")
                else:
                    logging.info(f"Detected motherboard: {board_name}. Checking it87 driver...")
                
                # Check if it's already loaded
                res = subprocess.run(["lsmod"], capture_output=True, text=True)
                if "it87" in res.stdout:
                    logging.info("it87 driver already loaded.")
                    return

                logging.info("Loading it87 driver with specific parameters...")
                
                # Path to the helper script in the project directory
                current_dir = os.path.dirname(os.path.abspath(__file__))
                helper_script = os.path.join(current_dir, "load_it87.sh")
                
                if os.path.exists(helper_script):
                    logging.info(f"Executing helper script: {helper_script}")
                    subprocess.run(["sudo", helper_script], check=True)
                    logging.info("it87 driver loaded successfully via helper script.")
                else:
                    logging.error(f"Helper script not found at {helper_script}")
        except Exception as e:
            logging.error(f"Failed to load it87 driver: {e}")

    def get_stats(self):
        now_ts = time.time()
        
        # Poll heavy hardware sensors only once per second
        if now_ts - self.last_update > 1.0 or not self.cached_stats:
            stats = {
                'cpu_temp': 0,
                'cpu_util': 0,
                'gpu_temp': 0,
                'gpu_util': 0,
                'mem_util': 0,
                'fan_rpm': 0,
                'pump_rpm': 0,
                'cpu_power': 0,
                'gpu_power': 0,
                'cpu_clock': 0,
                'gpu_clock': 0,
                'cpu_vid': 0
            }
            
            # CPU Utilization
            stats['cpu_util'] = int(psutil.cpu_percent())
            
            # Memory utilization
            mem = psutil.virtual_memory()
            stats['mem_util'] = int(mem.percent)
            
            # Fetch temps and fans once per cycle to save CPU
            try:
                temps_cache = psutil.sensors_temperatures()
            except:
                temps_cache = {}
                
            try:
                fans_cache = psutil.sensors_fans()
            except:
                fans_cache = {}

            # CPU Temperature & CPU Freq
            if temps_cache:
                if 'coretemp' in temps_cache:
                    stats['cpu_temp'] = int(temps_cache['coretemp'][0].current)
                elif 'k10temp' in temps_cache: # AMD Ryzen
                    stats['cpu_temp'] = int(temps_cache['k10temp'][0].current)
                elif 'cpu_thermal' in temps_cache: # RPi
                    stats['cpu_temp'] = int(temps_cache['cpu_thermal'][0].current)

            try:
                freq = psutil.cpu_freq()
                if freq:
                    stats['cpu_clock'] = int(freq.current)
            except Exception:
                pass
            
            # GPU Metrics
            if NVIDIA_SUPPORT:
                try:
                    handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                    gpu_temp = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                    util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                    power = pynvml.nvmlDeviceGetPowerUsage(handle)
                    clock = pynvml.nvmlDeviceGetClockInfo(handle, pynvml.NVML_CLOCK_GRAPHICS)
                    
                    stats['gpu_temp'] = int(gpu_temp)
                    stats['gpu_util'] = int(util.gpu)
                    stats['gpu_power'] = int(power / 1000) # milliwatts to watts
                    stats['gpu_clock'] = int(clock)
                except Exception as e:
                    logging.debug(f"NVIDIA stats error: {e}")
            else:
                # Try to get AMD GPU temp from sensors
                if temps_cache:
                    if 'amdgpu' in temps_cache:
                        stats['gpu_temp'] = int(temps_cache['amdgpu'][0].current)
                    elif 'nouveau' in temps_cache:
                        stats['gpu_temp'] = int(temps_cache['nouveau'][0].current)
            
            # Fans - native psutil
            if fans_cache:
                try:
                    # Prefer it8686 for this specific motherboard (Gigabyte)
                    if 'it8686' in fans_cache and len(fans_cache['it8686']) > 0:
                        rpm = fans_cache['it8686'][0].current
                    elif fans_cache.values():
                        # Fallback to the first available fan
                        rpm = list(fans_cache.values())[0][0].current
                    else:
                        rpm = 0
                    
                    stats['fan_rpm'] = int(rpm)
                    # Mock pump or use another fan header if none explicitly available
                    stats['pump_rpm'] = int(rpm * 1.5)
                except Exception as e:
                    logging.debug(f"Fan reading error: {e}")
                    pass
            
            # If the OS doesn't report any fans, provide a sensible mock value
            # to ensure the LCD UI layout functions as expected.
            if stats.get('fan_rpm', 0) == 0:
                stats['fan_rpm'] = 1200
            if stats.get('pump_rpm', 0) == 0:
                stats['pump_rpm'] = 2400
                
            self.cached_stats = stats
            self.last_update = now_ts
        else:
            stats = dict(self.cached_stats)

        # Always update the date/time on every call so the clock doesn't stutter

        now = datetime.datetime.now()
        # The JS app specifically took the FIRST CHARACTER of the year string due to slice(0, 1).
        stats['date_yearStar'] = int(str(now.year)[0])
        # The JS app took from character 2 onwards due to slice(2)
        stats['date_yearEnd'] = int(str(now.year)[2:])
        stats['date_month'] = now.month
        stats['date_date'] = now.day
        stats['date_hours'] = now.hour
        stats['date_minutes'] = now.minute
        stats['date_seconds'] = now.second
        
        # JS getDay(): 0=Sun, 1=Mon, 2=Tue...
        # Python isoweekday(): 1=Mon, 2=Tue, 7=Sun
        day = now.isoweekday()
        if day == 7:
            stats['date_day'] = 0
        else:
            stats['date_day'] = day
        
        return stats
