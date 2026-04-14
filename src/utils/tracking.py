import time
import psutil
import os
import threading
import logging

logger = logging.getLogger(__name__)

def format_time(seconds):
    """Formats raw seconds into a human-readable minutes & seconds string."""
    if seconds < 60:
        return f"{seconds:.2f} seconds"
    else:
        minutes = int(seconds // 60)
        remaining_seconds = seconds % 60
        return f"{minutes} minutes and {remaining_seconds:.2f} seconds"

class ResourceMonitor:
    def __init__(self):
        self.process = psutil.Process(os.getpid())
        self.max_memory_mb = 0
        self.cpu_percentages = []
        self._thread = None
        self._do_run = False

    def _monitor(self):
        """Background loop to track max RAM and CPU percentage."""
        while self._do_run:
            # Track Max RAM
            mem_info = self.process.memory_info()
            mem_mb = mem_info.rss / (1024 * 1024)
            if mem_mb > self.max_memory_mb:
                self.max_memory_mb = mem_mb
                
            # Track CPU
            self.cpu_percentages.append(psutil.cpu_percent(interval=0.1))
            time.sleep(1)

    def start(self):
        self._do_run = True
        self._thread = threading.Thread(target=self._monitor)
        self._thread.start()

    def stop_and_report(self, total_time, inference_time):
        if self._thread:
            self._do_run = False
            self._thread.join()

        avg_cpu = sum(self.cpu_percentages) / len(self.cpu_percentages) if self.cpu_percentages else 0

        logger.info("="*40)
        logger.info("          SYSTEM RESOURCE USAGE")
        logger.info("="*40)
        logger.info(f"      Total Execution Time : {format_time(total_time)}")
        logger.info(f"      Inference Time Only  : {format_time(inference_time)}")
        logger.info(f"      Max RAM Used         : {self.max_memory_mb:.2f} MB")
        logger.info(f"      Average CPU Usage    : {avg_cpu:.2f}%")
        logger.info("="*40 + "\n")
