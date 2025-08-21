import time
import threading

class Stats:
    def __init__(self):
        self._lock = threading.Lock()
        self.start_ts = time.time()
        self.ok = 0
        self.fail = 0
        self.total_ms = 0

    def mark_success(self, ms: int):
        with self._lock:
            self.ok += 1
            self.total_ms += ms

    def mark_failure(self, ms: int):
        with self._lock:
            self.fail += 1
            self.total_ms += ms

    def snapshot(self):
        with self._lock:
            processed = self.ok + self.fail
            avg_ms = (self.total_ms / processed) if processed else 0.0
            rate = processed / max(1e-9, (time.time() - self.start_ts)) * 60.0  # per minute
            return {
                "uptime_sec": int(time.time() - self.start_ts),
                "processed": processed,
                "success": self.ok,
                "failure": self.fail,
                "avg_processing_ms": round(avg_ms, 2),
                "throughput_wallets_per_min": round(rate, 2),
            }

stats = Stats()
