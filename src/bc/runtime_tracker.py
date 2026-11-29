import threading
import time

from src.repository import DBRepository
from src.data.UnitSystem import metric

WEEK_SECONDS = 7 * 24 * 60 * 60
Q_ = metric.Quantity


class RuntimeTracker:
    def __init__(self, now=None):
        self._lock = threading.RLock()
        self._active = None
        self._latest_pid = None
        self._restored = False

    def _ensure_restored(self):
        if self._restored:
            return
        self._restored = True
        restored = DBRepository.db_runtime_read_active()
        if restored is not None:
            self._active = {
                "started_at": restored["started_at"],
                "duration": restored["duration"],
            }
            self._latest_pid = restored["duration"]

    def _runtime_seconds(self, quantity):
        if quantity is None:
            return None
        try:
            if getattr(quantity, "units", None) is not None:
                quantity = quantity.to("second")
            return float(quantity.magnitude)
        except (AttributeError, TypeError, ValueError):
            try:
                return float(quantity)
            except (TypeError, ValueError):
                return None

    def sample(self, quantity, now=None):
        if now is None:
            now = time.time()

        with self._lock:
            self._ensure_restored()
            runtime_seconds = self._runtime_seconds(quantity)

            if runtime_seconds is None or runtime_seconds <= 0:
                if self._active is not None:
                    self._finalize_active(now)
                self._latest_pid = None
                return

            if self._active is None:
                self._active = {
                    "started_at": max(0.0, now - runtime_seconds),
                    "duration": runtime_seconds,
                }
            else:
                latest = self._latest_pid
                if latest is not None and runtime_seconds < latest:
                    self._finalize_active(now)
                    self._active = {
                        "started_at": max(0.0, now - runtime_seconds),
                        "duration": runtime_seconds,
                    }
                else:
                    self._active["duration"] = runtime_seconds

            self._latest_pid = runtime_seconds
            DBRepository.db_runtime_save_active(
                self._active["started_at"],
                self._active["duration"],
            )

    def _finalize_active(self, ended_at):
        if self._active is None:
            return
        active = self._active
        DBRepository.db_runtime_finalize(
            active["started_at"],
            active["duration"],
            ended_at,
        )
        self._active = None
        self._latest_pid = None

    def finalize(self, quantity=None, now=None):
        if now is None:
            now = time.time()

        with self._lock:
            self._ensure_restored()
            if quantity is not None:
                runtime_seconds = self._runtime_seconds(quantity)
                if runtime_seconds is not None and runtime_seconds > 0:
                    if self._active is None:
                        self._active = {
                            "started_at": max(0.0, now - runtime_seconds),
                            "duration": runtime_seconds,
                        }
                    else:
                        latest = self._latest_pid
                        if latest is not None and runtime_seconds < latest:
                            self._finalize_active(now)
                            self._active = {
                                "started_at": max(0.0, now - runtime_seconds),
                                "duration": runtime_seconds,
                            }
                        else:
                            self._active["duration"] = runtime_seconds
                    self._latest_pid = runtime_seconds

            self._finalize_active(now)

    def get_last_week(self, now=None):
        if now is None:
            now = time.time()

        with self._lock:
            self._ensure_restored()
            cutoff = now - WEEK_SECONDS
            DBRepository.db_runtime_prune_before(cutoff)

            completed = DBRepository.db_runtime_read_completed_since(cutoff)
            total = sum(cycle["duration"] for cycle in completed)

            if self._active is not None:
                active_started_at = self._active["started_at"]
                if active_started_at >= cutoff:
                    total += self._active["duration"]
                else:
                    total += max(0.0, now - max(cutoff, active_started_at))

            return Q_(total, "second")


runtime_tracker = RuntimeTracker()
