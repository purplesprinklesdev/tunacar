
import time

import obd
import pint
from obd import OBDCommand

from src import defaults
from src.bc.poller import get_poller
from src.data.DataTypes import DBWriteable, OBDQueryable
from src.data.UnitSystem import metric
from src.repository import DBRepository

FUZZ_FACTOR_SCALE = 0.8
Q_ = metric.Quantity

# TODO: Implement
def request_instant(data: OBDQueryable):
    # request from bt repository
    return 0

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

# TODO: Implement
def clear_dtc():
    # send obd.commands.CLEAR_DTC in the repo
    return True

# TODO: Implement
def bt_connection_status():
    return 0;

# TODO: Implement
def bt_open():
    return True;

# TODO: Implement
def bt_close():
    return True;

# TODO: Implement
def db_connection_status():
    return DBRepository.db_connection_status()

# TODO: Implement
def db_open(db_path: str):
    return DBRepository.db_open(db_path)

# TODO: Implement
def db_close():
    return DBRepository.db_close()
