
import sched
import time

from src.bc import bc
from src.data.DataTypes import QueryableAndWriteable
from src.repository import DBRepository

#from typing_extensions import overload

def poll_job(type: QueryableAndWriteable):
    data = bc.request_instant(type)
    DBRepository.db_create(data)

class Poller:
    def __init__(self, type, frequency):
        self._scheduler = sched.scheduler(time.time, time.sleep)
        self.frequency = frequency
        self.type = type

    def start(self):
        self._event = self._scheduler.enter(self.frequency, 1, self._run_job)

    def stop(self):
        self._scheduler.cancel(self._event)

    def _run_job(self):
        poll_job(self.type)
        self.last_poll_timestamp = time.time()
        self._event = self._scheduler.enter(self.frequency, 1, self._run_job)

pollers = {}

def start_polling(type, frequency: float):
    if is_poller_running(type):
        return False
    else:
        poller = Poller(type, frequency)
        poller.start()
        pollers.update({type.__class__.__name__: poller})
        return True

def stop_polling(type):
    poller = pollers.pop(type.__class__.__name__, None)
    if poller is None:
        return False
    else:
        poller.stop()
        return True

def is_poller_running(type):
    return type.__class__.__name__ in pollers

def get_poller(type):
    return pollers.get(type.__class__.__name__, None)
