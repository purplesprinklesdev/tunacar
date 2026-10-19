
import sched
import time
from enum import Enum

from src.bc import bc

GET_DTC_POLLING_RATE_SECS = 5

class Poller:
    def __init__(self, job):
        self._scheduler = sched.scheduler(time.time, time.sleep)
        self.job = job

    def start(self):
        self._event = self._scheduler.enter(GET_DTC_POLLING_RATE_SECS, 1, self._run_job)

    def stop(self):
        self._scheduler.cancel(self._event)

    def _run_job(self):
        self.job()
        self.last_poll_timestamp = time.time()
        self._event = self._scheduler.enter(GET_DTC_POLLING_RATE_SECS, 1, self._run_job)
        return 0

class PollerType(Enum):
    GET_DTC = bc.get_dtc

pollers = {}

def start_polling(type: PollerType):
    if type.name in pollers:
        return False
    else:
        poller = Poller(type.value)
        poller.start()
        pollers.update({type.name: poller})
        return True

def stop_polling(type: PollerType):
    poller = pollers.pop(type.name, None)
    if poller is None:
        return False
    else:
        poller.stop()
        return True
