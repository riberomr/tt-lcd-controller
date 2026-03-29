import usb.core
import usb.util
import time
import logging

logging.basicConfig(level=logging.INFO)

VID = 0x5131
PIDs = [0x2007, 0x2008]

def test_lcd_zero_start():
    print("Searching for LCD...")
    device = None
    for pid in PIDs:
        device = usb.core.find(idVendor=VID, idProduct=pid)
        if device is not None:
            print(f"Found device VID:0x{VID:04X} PID:0x{pid:04X}")
            break
            
    if device is None:
        print("Device not found.")
        return

    try:
        if device.is_kernel_driver_active(0):
            print("Detaching kernel driver...")
            device.detach_kernel_driver(0)
            
        device.set_configuration()
        
        # KEY: Explicitly set interface altsetting to 0 to "wake up" the device
        print("Sending SET INTERFACE request...")
        device.set_interface_altsetting(interface=0, alternate_setting=0)
        
        print("Waiting 0.5 seconds before first packet...")
        time.sleep(0.5)
        
        cfg = device.get_active_configuration()
        intf = cfg[(0,0)]
        ep_out = usb.util.find_descriptor(
            intf,
            custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_OUT
        )
        
        if ep_out is None:
            print("No OUT endpoint found.")
            return

        # Let's try sending exactly what the JS does immediately.
        print("--- PHASE 2: Sending Telemetry Packets ---")
        # The device expects the payload WITHOUT the Report ID (which is stripped by node-hid on Windows)
        # It expects exactly: [0, 1, 2, cpu_TempStart, cpu_TempEnd, ...]
        payload = [0] * 64
        payload[0] = 0
        payload[1] = 1
        payload[2] = 2
        
        # CPU Temp is at indices 3 and 4 in the wire protocol
        payload[3] = 42 # CPU Temp start
        payload[4] = 0  # CPU Temp end
        
        # GPU Temp is at indices 13 and 14
        payload[13] = 42 # GPU Temp start
        payload[14] = 0
        
        # Date is around 25-32
        payload[25], payload[26] = 2, 26
        payload[27], payload[28] = 3, 24

        
        # The JS sends data every 200ms.
        for i in range(100):
            try:
                device.write(ep_out.bEndpointAddress, payload, timeout=1000)
                if i % 10 == 0:
                    print(f"Sent {i} real packets...")
                time.sleep(0.2)
            except Exception as e:
                print(f"Write error: {e}")
                break
                
        print("Finished.")
        usb.util.dispose_resources(device)
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_lcd_zero_start()
