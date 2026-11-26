import sched
import time
from datetime import datetime, timezone
from threading import Lock

from src import defaults
from src.bc import bc
from src.data.Alert import Alert, AlertType
from src.data.DataTypes import ALERTABLE_DATA_TYPES, Alertable
from src.data.UnitSystem import metric


class AlertPoller:
    def __init__(self, frequency):
        if not frequency > 0:
            raise ValueError("frequency must be greater than zero")
        self.frequency = frequency
        self._scheduler = sched.scheduler(time.time, time.sleep)
        self._event = None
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
        return self._event is not None

    def start(self):
        self._event = self._scheduler.enter(self.frequency, 1, self._run_job)

    def stop(self):
        if self._event is not None:
            self._scheduler.cancel(self._event)
            self._event = None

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

    def _run_job(self):
        self.poll_once()
        self.last_poll_timestamp = time.time()
        if self._event is not None:
            self._event = self._scheduler.enter(self.frequency, 1, self._run_job)

_alert_poller = None
_alert_poller_lock = Lock()


def get_alerts() -> list[Alert]:
    """Return a snapshot of the alerts currently tracked by the poller."""
    with _alert_poller_lock:
        if _alert_poller is None:
            return []
        return _alert_poller.get_alerts()


def start_polling_alerts(frequency: float = defaults.POLLING_FREQUENCY):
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
