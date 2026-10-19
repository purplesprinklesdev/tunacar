import pint

from bc import bc, poller
from src.data.DataTypes import OBDQueryable, Pollable


def request_instant(data: OBDQueryable):
    """Request the instantaneous value of this data point from the repository
    ## Parameters
     - data: The data type to request
    ## Returns
    The current value of data
    """
    return bc.request_instant(data)

def request_historical(data: Pollable, timescale: pint.Quantity, resolution: int):
    """Request historical data points of the provided type from the repository
    ## Parameters
     - data: The data type to request
     - Relative to current time, how far back the oldest data point should be
     - Number of data points to request
    ## Returns
    A list of type data, containing in order the data points requested
    """
    return bc.request_historical(data, timescale, resolution)

# TODO: Implement
def clear_dtc(pid):
    """Request to clear a DTC
    ## Parameters
     - pid: The pid of the DTC to clear
    ## Returns
    True if the clear was successful, False if not
    """
    return False

# TODO: Implement
#def poll_alerts():
#    return 0

def start_polling(type: poller.PollerType):
    """Start the polling service for type
    ## Parameters
     - type: The type of polling service to start
    ## Returns
    True if the service started, False if not
    Returns False if
    """
    return poller.start_polling(type)

def stop_polling(type: poller.PollerType):
    """Start the polling service for type
    ## Parameters
     - type: The type of polling service to start
    ## Returns
    True if the service started, False if not
    """
    return poller.stop_polling(type)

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
