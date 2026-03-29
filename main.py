import time
import logging
from sensor_tracker import SensorTracker
from lcd_controller import LCDController

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    logging.info("Starting TT Segment LCD Python Bridge")
    tracker = SensorTracker()
    controller = LCDController()
    
    try:
        while True:
            # Reconnect if lost
            if not controller.device:
                logging.info("Attempting to reconnect...")
                controller.connect()
                if not controller.device:
                    time.sleep(3) # Wait before retry
                    continue
            
            stats = tracker.get_stats()
            # logging.debug(f"Sending stats: {stats}")
            
            success = controller.send_stats(stats)
            if not success:
                logging.warning("Failed to send stats. Will reconnect.")
            
            time.sleep(0.2) # Keeping it at 200ms to prevent LCD flickering
            
    except KeyboardInterrupt:
        logging.info("Exiting gracefully.")
    finally:
        controller.close()

if __name__ == "__main__":
    main()
