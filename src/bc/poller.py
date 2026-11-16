
import threading
import time

from src.bc import bc
from src.data.DataTypes import OBDQueryable, QueryableAndWriteable
from src.repository import DBRepository


def write_current_data(type: QueryableAndWriteable):
    quantity = bc.request_instant(type)
    if quantity is None:
        return
    type.quantity = quantity
    DBRepository.db_create(type)

class Poller:
    def __init__(self, type, frequency: float, write_data: bool, callback):
        self.type = type
        self.frequency = frequency
        self.write_data = write_data
        self.callback = callback
        self._stop_event = threading.Event()


    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_event.set()
        if threading.current_thread() is not self._thread:
            self._thread.join()

    def _run(self):
        while not self._stop_event.wait(self.frequency):
            self._run_job()

    def _run_job(self):
        if self.write_data:
            write_current_data(self.type)
        if self.callback is not None:
            self.callback()
        self.last_poll_timestamp = time.time()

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
