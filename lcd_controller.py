import time
import logging
import usb.core
import usb.util

class LCDController:
    # Based on findings in the extracted util/device.js
    VID = 0x5131 # 20785
    PIDs = [0x2007, 0x2008] # 8199, 8200

    def __init__(self):
        self.device = None
        self.ep_out = None
        self.connect()

    def connect(self):
        for pid in self.PIDs:
            self.device = usb.core.find(idVendor=self.VID, idProduct=pid)
            if self.device is not None:
                break
                
        if self.device is None:
            logging.warning("No TT Segment LCD found.")
            return False

        try:
            # Detach kernel driver if active to allow raw access
            if self.device.is_kernel_driver_active(0):
                self.device.detach_kernel_driver(0)
                
            # Set active configuration
            self.device.set_configuration()
            
            # KEY: Explicitly set interface altsetting to 0 to "wake up" the device
            # This was identified in Wireshark captures as part of the startup sequence.
            self.device.set_interface_altsetting(interface = 0, alternate_setting = 0)
            time.sleep(0.5)
            
            # Find the OUT endpoint
            cfg = self.device.get_active_configuration()
            intf = cfg[(0,0)]
            self.ep_out = usb.util.find_descriptor(
                intf,
                custom_match= \
                lambda e: \
                    usb.util.endpoint_direction(e.bEndpointAddress) == \
                    usb.util.ENDPOINT_OUT)
            
            if self.ep_out is None:
                logging.error("Failed to find OUT endpoint")
                return False
                
            logging.info(f"Successfully connected to the LCD device via raw PyUSB.")
            return True
        except Exception as e:
            logging.error(f"Error opening LCD device via PyUSB: {e}")
            self.device = None
            return False

    def send_stats(self, stats):
        if not self.device or not self.ep_out:
            return False
            
        # The LCD expects exactly 64 bytes on the BULK/INTERRUPT OUT endpoint
        # Windows node-hid strips the Report ID (which is the first byte in JS array)
        # Therefore, all payload indices are shifted back by -1 compared to JS
        payload = [0] * 64
        
        # Headers (Originally 1, 0, 1, 2)
        payload[0] = 0
        payload[1] = 1
        payload[2] = 2
        
        def get_rate(v):
            v = max(0, min(int(v), 9999))
            return v // 100, v % 100

        # CPU Temp
        c_temp = stats.get('cpu_temp', 0)
        payload[3] = int(c_temp)
        payload[4] = int((c_temp - int(c_temp)) * 100)
        payload[5] = 0 # Celsius
        payload[6] = min(int(stats.get('cpu_util', 0)), 100)
        
        # CPU Power
        c_p = stats.get('cpu_power', 0)
        payload[7] = int(c_p) % 100
        payload[8] = int((c_p - int(c_p)) * 100)
        payload[34] = int(c_p) // 100
        
        # CPU Base-10 Clocks
        payload[9], payload[10] = get_rate(stats.get('cpu_clock', 0))
        payload[11], payload[12] = get_rate(stats.get('cpu_vid', 0))
        
        # GPU Temp
        g_temp = stats.get('gpu_temp', 0)
        payload[13] = int(g_temp)
        payload[14] = int((g_temp - int(g_temp)) * 100)
        payload[15] = 0 # Celsius
        payload[16] = min(int(stats.get('gpu_util', 0)), 100)
        
        # GPU Power
        g_p = stats.get('gpu_power', 0)
        payload[17] = int(g_p) % 100
        payload[18] = int((g_p - int(g_p)) * 100)
        payload[35] = int(g_p) // 100
        
        # GPU Base-10 Clocks & Fans
        payload[19], payload[20] = get_rate(stats.get('gpu_clock', 0))
        payload[21], payload[22] = get_rate(stats.get('fan_rpm', 0))
        payload[23], payload[24] = get_rate(stats.get('pump_rpm', 0))
        
        # Time and memory stats
        payload[25] = stats.get('date_yearStar', 2)
        payload[26] = stats.get('date_yearEnd', 26)
        payload[27] = stats.get('date_month', 1)
        payload[28] = stats.get('date_date', 1)
        payload[29] = stats.get('date_hours', 1)
        payload[30] = stats.get('date_minutes', 0)
        payload[31] = stats.get('date_seconds', 0)
        payload[32] = stats.get('date_day', 1)
        
        payload[33] = min(int(stats.get('mem_util', 0)), 100)
        
        try:
            # Write 64 bytes via INTERRUPT OUT endpoint
            self.device.write(self.ep_out.bEndpointAddress, payload, timeout=2000)
            return True
        except Exception as e:
            logging.error(f"Error communicating with LCD via pyusb: {e}")
            self.device = None # Force a reconnect on next try
            return False

    def close(self):
        if self.device:
            try:
                usb.util.dispose_resources(self.device)
            except:
                pass
            self.device = None
