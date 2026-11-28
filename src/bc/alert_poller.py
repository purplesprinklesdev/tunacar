import time
import traceback
from datetime import datetime, timezone
from threading import Event, Lock, Thread

from src import defaults
from src.bc import bc
from src.data.Alert import Alert, AlertType
from src.data.DataTypes import ALERTABLE_DATA_TYPES, Alertable
from src.data.UnitSystem import metric

# EDIT: Removed `import sched`. The poller used to queue its job with
# sched.scheduler.enter(), but nothing ever called scheduler.run(), so the job
# never executed and get_alerts() always returned []. Polling now runs on a
# background thread instead (see start() / _run_loop() below).


class AlertPoller:
    def __init__(self, frequency):
        if not frequency > 0:
            raise ValueError("frequency must be greater than zero")
        self.frequency = frequency
        # EDIT: Replaced the sched.scheduler and its queued event with a worker
        # thread plus a stop Event. scheduler.run() blocks the thread that calls
        # it, so running it on Kivy's main thread would freeze the UI. A daemon
        # thread polls in the background, and the Event lets stop() wake it up
        # straight away instead of waiting for the current sleep to finish.
        self._thread: Thread | None = None
        self._stop_event = Event()
        self.last_poll_timestamp = None
        self._alerts: dict[type[Alertable], Alert] = {}
        self._alerts_lock = Lock()

    def _set_alert(self, data_type: type[Alertable], alert: Alert | None):
        with self._alerts_lock:
            if alert is None:
                # Remove alert from list if you set to None
                self._alerts.pop(data_type, None)
            else:
                self._alerts[data_type] = alert

    def get_alerts(self) -> list[Alert]:
        with self._alerts_lock:
            return list(self._alerts.values())

    def is_running(self):
        # EDIT: Running now means "the worker thread is alive" instead of
        # "an event is queued on the scheduler".
        return self._thread is not None and self._thread.is_alive()

    def start(self):
        # EDIT: start() now launches the worker thread that actually runs the
        # polling loop. Before, it only queued an event that never ran.
        # Each run gets a fresh Event. If an old thread is still finishing a
        # poll after stop(), it keeps its own (already set) Event and exits,
        # instead of being revived by this new run.
        if self.is_running():
            return
        self._stop_event = Event()
        self._thread = Thread(
            target=self._run_loop,
            args=(self._stop_event,),
            name="AlertPoller",
            daemon=True,  # don't keep the app process alive on exit
        )
        self._thread.start()

    def stop(self):
        # EDIT: stop() now signals the worker thread to exit, replacing
        # scheduler.cancel(). It doesn't join() the thread, so the caller (the
        # UI thread) never blocks waiting on an in-progress OBD query.
        if self._thread is None:
            return
        self._stop_event.set()
        self._thread = None

    def poll_once(self):
        for data_type in ALERTABLE_DATA_TYPES:
            value = bc.request_instant(data_type())
            if value is None:
                continue

            safe_min, safe_max = data_type.safe_range
            value = metric.Quantity(value.magnitude, str(value.units)).to(safe_min.units)
            safe_max = safe_max.to(safe_min.units)

            if value < safe_min:
                alert_type = AlertType.LOW
            elif value > safe_max:
                alert_type = AlertType.HIGH
            else:
                self._set_alert(data_type, None)
                continue

            self._set_alert(
                data_type,
                Alert(
                    data_type=data_type,
                    alert_type=alert_type,
                    value=value,
                    safe_range=(safe_min, safe_max),
                    timestamp=datetime.now(timezone.utc),
                )
            )

    def _run_loop(self, stop_event: Event):
        # EDIT: Replaces _run_job(), which re-queued itself on the scheduler.
        # stop_event.wait(frequency) sleeps for one interval, but returns True
        # right away when stop() is called, which ends the loop. As before, the
        # first poll happens one interval after start().
        while not stop_event.wait(self.frequency):
            # EDIT: Catch errors from a single poll. On a background thread, an
            # uncaught exception (e.g. a bad OBD response or unit conversion)
            # would silently kill the thread and alerts would stop updating for
            # the rest of the session. Now it's printed and the next poll still runs.
            try:
                self.poll_once()
            except Exception:
                print("WARNING: alert poll failed")
                traceback.print_exc()
            self.last_poll_timestamp = time.time()

_alert_poller = None
_alert_poller_lock = Lock()


def get_alerts() -> list[Alert]:
    """Return a snapshot of the alerts currently tracked by the poller."""
    with _alert_poller_lock:
        if _alert_poller is None:
            return []
        return _alert_poller.get_alerts()


def start_polling_alerts(frequency: float):
    """Start checking all registered alertable data types at a fixed interval."""
    global _alert_poller
    with _alert_poller_lock:
        if _alert_poller is not None and _alert_poller.is_running():
            return False
        if not frequency > 0:
            raise ValueError("frequency must be greater than zero")
        if _alert_poller is None:
            _alert_poller = AlertPoller(frequency)
        else:
            _alert_poller.frequency = frequency
        _alert_poller.start()
    return True


def stop_polling_alerts():
    """Stop the alert polling service if it is running."""
    with _alert_poller_lock:
        if _alert_poller is None or not _alert_poller.is_running():
            return False
        _alert_poller.stop()
    return True
