import time
import traceback
from datetime import datetime, timezone
from threading import Event, Lock, Thread

from src import defaults
from src.bc import bc
from src.data.Alert import Alert, AlertCriticality, AlertType
from src.data.DataTypes import ALERTABLE_DATA_TYPES, Alertable
from src.data.UnitSystem import metric


class AlertPoller:
    def __init__(self, frequency):
        if not frequency > 0:
            raise ValueError("frequency must be greater than zero")
        self.frequency = frequency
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
        return self._thread is not None and self._thread.is_alive()

    def start(self):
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
        if self._thread is None:
            return
        self._stop_event.set()
        self._thread = None

    def poll_once(self):
        for data_type in ALERTABLE_DATA_TYPES:
            force = hasattr(data_type, 'force') and data_type.force
            value = bc.request_instant(data_type(), force)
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
                    criticality=AlertCriticality.CRITICAL,
                    value=value,
                    safe_range=(safe_min, safe_max),
                    timestamp=datetime.now(timezone.utc),
                )
            )

    def _run_loop(self, stop_event: Event):
        while not stop_event.wait(self.frequency):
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
