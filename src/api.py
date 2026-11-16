import pint
from typing import Callable

from src import defaults
from src.bc import alert_poller, bc, poller
from src.data.Alert import Alert, AlertType
from src.data.DataTypes import Alertable, DBWriteable, OBDQueryable
from src.data.DTCCommand import DTCCommand


def request_instant(data: OBDQueryable):
    """Request the instantaneous value of this data point from the repository
    ## Parameters
     - data: The data type to request
    ## Returns
    The current value of data as a pint Quantity
    """
    return bc.request_instant(data)

def request_safe_range(data: Alertable) -> tuple[pint.Quantity, pint.Quantity]:
    """Get the configured safe range for this alertable data point."""
    return data.safe_range

def request_historical(data: DBWriteable, timescale: pint.Quantity, resolution: int):
    """Request historical data points of the provided type from the repository
    ## Parameters
     - data: The data type to request
     - timescale: Relative to current time, how far back the oldest data point should be
     - resolution: Number of data points to request
    ## Returns
    A list of pint Quantities, containing in order the data points requested
    """
    return bc.request_historical(data, timescale, resolution)

def get_dtc():
    """Request all thrown DTCs
    ## Returns
    A list of tuples where the first element of each tuple is the code
    and the second element of each tuple is the message
    """
    return bc.query_dtc(DTCCommand.GET_DTC)

def clear_dtc():
    """Request to clear all DTCs
    """
    bc.query_dtc(DTCCommand.CLEAR_DTC)

def start_polling_alerts(callback: Callable[[Alert], None], frequency: float = defaults.POLLING_FREQUENCY):
    """Start checking alertable data types and call back for out-of-range values.

    The callback receives an Alert instance for each out-of-range reading.
    """
    return alert_poller.start_polling_alerts(callback, frequency)

def stop_polling_alerts():
    """Stop the alert polling service."""
    return alert_poller.stop_polling_alerts()

def start_polling(type: OBDQueryable, frequency: float = defaults.POLLING_FREQUENCY,
                  write_data: bool = True, callback = None):
    """Start the polling service for type
    ## Parameters
     - type: The type of polling service to start
     - frequency: How long to wait between polls
     - write_data: True if the poller should write to the DB, this must be
                   set to False if type does not implement DBWriteable
     - callback: A callback function to run each time the poll runs
    ## Returns
    True if the service started, False if not
    Returns False if this poll has already started
    """
    return poller.start_polling(type, frequency, write_data, callback)

def stop_polling(type: OBDQueryable):
    """Start the polling service for type
    ## Parameters
     - type: The type of polling service to stop
    ## Returns
    True if the service stopped, False if it didn't exist
    """
    return poller.stop_polling(type)

def bt_connection_status():
    """Get the connection status of the OBD-II Bluetooth Transmitter
    ## Returns
    True if a bluetooth connection is established, False if not
    """
    return bc.bt_connection_status()

def bt_open(debug: bool = defaults.DEBUG_MODE, port: int = defaults.DEBUG_PORT):
    """Attempt to connect to the OBD-II Bluetooth Transmitter
    ## Parameters
     - debug: If True, connect to emulator via TCP. If False, connect to car via bluetooth
     - port: TCP port to use if debug is True
    ## Returns
    True if the bluetooth connection was sucessfully established,
    False if the connection failed or if the connection was already open
    """
    return bc.bt_open(debug, port)

def bt_close():
    """Attempt to close the connection to the OBD-II Bluetooth Transmitter
    ## Returns
    True if the bluetooth connection was sucessfully closed,
    False if the close failed or if the connection was already closed
    """
    return bc.bt_close()

def db_connection_status():
    """Get the connection status of the database
    ## Returns
    True if a database connection is established, False if not
    """
    return bc.db_connection_status()

def db_open(db_path: str = defaults.DB_PATH):
    """Attempt to connect to the database
    ## Parameters
     - db_path: Filepath to the database
    ## Returns
    True if the database connection was sucessfully established,
    False if the connection failed or if the connection was already open
    """
    return bc.db_open(db_path)

def db_close():
    """Attempt to close connection to the database
    ## Returns
    True if the database connection was sucessfully closed,
    False if the close failed or if the connection was already closed
    """
    return bc.db_close()
