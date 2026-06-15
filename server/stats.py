import threading
import time


class DownloadStats:

    def __init__(self):

        self.total_bytes = 0
        self.start_time = time.time()
        self.lock = threading.Lock()

    def add(self,n):

        with self.lock:
            self.total_bytes += n

    def speed(self):

        elapsed = time.time() - self.start_time

        if elapsed == 0:
            return 0

        return self.total_bytes / elapsed


stats = DownloadStats()
