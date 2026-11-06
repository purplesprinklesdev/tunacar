
import time

import pint

from src import defaults
from src.bc.poller import get_poller
from src.data.DataTypes import DBWriteable, OBDQueryable
from src.data.UnitSystem import metric
from src.repository import BTRepository, DBRepository

FUZZ_FACTOR_SCALE = 0.8
Q_ = metric.Quantity

def request_instant(data: OBDQueryable):
    return BTRepository.query(data)

def request_historical(data_type: DBWriteable, timescale: pint.Quantity, resolution: int):
    poller = get_poller(data_type)
    poll_frequency = defaults.POLLING_FREQUENCY if poller is None else poller.frequency

    read_frequency = timescale.to("second") / resolution
    current = Q_(time.time(), "second")
    fuzz_factor = Q_(poll_frequency * FUZZ_FACTOR_SCALE, "second")

    result = []
    for i in range(resolution):
       search_center = current - read_frequency * i
       upper_bound = search_center + fuzz_factor
       lower_bound = search_center - fuzz_factor

       result.append(DBRepository.db_read_one_in_range(data_type, lower_bound, upper_bound))

    return result

def query_dtc(command: BTRepository.DTCCommand):
    return BTRepository.query_dtc(command)

def bt_connection_status():
    return BTRepository.bt_connection_status()

def bt_open(debug: bool, port: int):
    return BTRepository.bt_open(debug, port)

def bt_close():
    return BTRepository.bt_close()

def db_connection_status():
    return DBRepository.db_connection_status()

def db_open(db_path: str):
    return DBRepository.db_open(db_path)

def db_close():
    return DBRepository.db_close()
