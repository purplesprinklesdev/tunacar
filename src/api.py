import pint

from src.bc import bc, poller
from src import defaults
from src.data.DataTypes import DBWriteable, OBDQueryable
from src.data.DTCCommand import DTCCommand


def request_instant(data: OBDQueryable):
    """Request the instantaneous value of this data point from the repository
    ## Parameters
     - data: The data type to request
    ## Returns
    The current value of data
    """
    return bc.request_instant(data)

def request_historical(data: DBWriteable, timescale: pint.Quantity, resolution: int):
    """Request historical data points of the provided type from the repository
    ## Parameters
     - data: The data type to request
     - Relative to current time, how far back the oldest data point should be
     - Number of data points to request
    ## Returns
    A list of type data, containing in order the data points requested
    """
    return bc.request_historical(data, timescale, resolution)

def get_dtc():
    """Request all thrown DTCs
    ## Returns
    A list of tuples where the first element is the code and the second element is the message
    """
    return bc.query_dtc(DTCCommand.GET_DTC)

def clear_dtc():
    """Request to clear all DTCs
    ## Returns
    True if the clear was successful, False if not
    """
    return bc.query_dtc(DTCCommand.CLEAR_DTC)

# TODO: Implement
#def get_alerts():
#    return 0

def start_polling(type: DBWriteable, frequency: float = defaults.POLLING_FREQUENCY):
    """Start the polling service for type
    ## Parameters
     - type: The type of polling service to start
     - frequency: How long to wait between polls
    ## Returns
    True if the service started, False if not
    Returns False if this poll has already started
    """
    return poller.start_polling(type, frequency)

def stop_polling(type: DBWriteable):
    """Start the polling service for type
    ## Parameters
     - type: The type of polling service to stop
    ## Returns
    True if the service stopped, False if it didn't exist
    """
    return poller.stop_polling(type)

def bt_connection_status():
    return bc.bt_connection_status()

def bt_open(use_mock: bool = False):
    return bc.bt_open(use_mock)

def bt_close():
    return bc.bt_close()

def db_connection_status():
    return bc.db_connection_status()

def db_open(db_path: str = defaults.DB_PATH):
    return bc.db_open(db_path)

def db_close():
    return bc.db_close()
