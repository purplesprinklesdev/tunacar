
import time

import obd
import pint
import poller
from obd import OBDCommand

from ..data.DataTypes import DBWriteable, OBDQueryable, Pollable

FUZZ_FACTOR_SCALE = 0.8

def request_instant(data: OBDQueryable):
    # request from repository
    return 0

def request_historical(data: Pollable, timescale: pint.Quantity, resolution: int):
    ureg = pint.UnitRegistry()

    frequency = timescale.to(ureg.second) / resolution
    fuzz_factor = data.frequency * FUZZ_FACTOR_SCALE * ureg.second
    current = time.time() * ureg.second

    result = []

    for i in range(resolution):
       search_center = current - frequency * i
       upper_bound = search_center + fuzz_factor
       lower_bound = search_center - fuzz_factor
       # call repository: select one between upper bound and lower bound
       # append to result

    return result

# TODO: Implement
def clear_dtc():
    # send obd.commands.CLEAR_DTC in the repo
    return True

# TODO: Implement
def get_dtc():
    # send obd.commands.GET_DTC in the repo
    print("Now running DTC checker")
    return 0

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
    return 0;

# TODO: Implement
def db_open():
    return True;

# TODO: Implement
def db_close():
    return True;

def start_polling_dtc():
    dtc_poller = poller.Poller(get_dtc)
    dtc_poller.start()

def stop_polling_dtc():
    dtc_poller = poller.Poller(get_dtc)
    dtc_poller.start()
