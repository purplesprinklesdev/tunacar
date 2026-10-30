
import sched
import time

from src.bc import bc
from src.data.DataTypes import OBDQueryable, QueryableAndWriteable
from src.repository import DBRepository


def write_current_data(type: QueryableAndWriteable):
    data = bc.request_instant(type)
    DBRepository.db_create(data)

class Poller:
    def __init__(self, type, frequency: float, write_data: bool, callback):
        self._scheduler = sched.scheduler(time.time, time.sleep)
        self.type = type
        self.frequency = frequency
        self.write_data = write_data
        self.callback = callback


    def start(self):
        self._event = self._scheduler.enter(self.frequency, 1, self._run_job)

    def stop(self):
        self._scheduler.cancel(self._event)

    def _run_job(self):
        if self.write_data:
            write_current_data(self.type)
        if self.callback is not None:
            self.callback()
        self.last_poll_timestamp = time.time()
        self._event = self._scheduler.enter(self.frequency, 1, self._run_job)

pollers = {}

def start_polling(type: OBDQueryable, frequency: float, write_data: bool, callback):
    if is_poller_running(type):
        return False
    else:
        poller = Poller(type, frequency, write_data, callback)
        poller.start()
        pollers.update({type.__class__.__name__: poller})
        return True

def stop_polling(type: OBDQueryable):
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
