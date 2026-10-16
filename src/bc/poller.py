
import sched
import time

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
