from typing import Any

import pint

from src import defaults
from src.bc import alert_poller, bc
from src.data.Alert import Alert, AlertType
from src.data.DataTypes import Alertable, DBWriteable, OBDQueryable, QueryableAndWriteable
from src.data import DataTypes
from src.data.DTCCommand import DTCCommand

from src.data.UnitSystem import metric
Q_ = metric.Quantity

def request_instant(data: OBDQueryable, force: bool = False) -> Any | None:
    """Request the instantaneous value of this data point from the repository
    ## Parameters
     - data: The data type to request
     - force: If False, (default), do nothing and return None if command is not on
     the approved commands list. If True, skip this check. Set to True for custom commands
    ## Returns
    The decoded current value of data, or None when unavailable
    """
    return bc.request_instant(data, force)

def poll_engine_runtime():
    """Sample the OBD RUN_TIME PID and update backend engine-cycle tracking."""
    return bc.poll_engine_runtime()

def get_engine_runtime_last_week():
    """Return total engine runtime in the rolling past seven days as seconds."""
    return bc.get_engine_runtime_last_week()

def finalize_engine_runtime():
    """Finalize the current engine cycle using a final OBD snapshot."""
    return bc.finalize_engine_runtime()

def request_safe_range(data: Alertable) -> tuple[pint.Quantity, pint.Quantity]:
    """Get the configured safe range for this alertable data point."""
    return data.safe_range

def request_historical(data: DBWriteable, timescale: pint.Quantity, resolution: int, frequency=defaults.POLLING_FREQUENCY):
    """Request historical data points of the provided type from the repository
    ## Parameters
     - data: The data type to request
     - timescale: Relative to current time, how far back the oldest data point should be
     - resolution: Number of data points to request
     - frequency: Optionally, the distance between each measurement
    ## Returns
    A list of pint Quantities, containing in order the data points requested
    """
    return bc.request_historical(data, timescale, resolution, frequency)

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

def get_alerts() -> list[Alert]:
    """Get the currently active alerts for all alertable data points."""
    return alert_poller.get_alerts()

def start_polling_alerts(frequency: float = defaults.POLLING_FREQUENCY):
    """Start checking alertable data types and tracking out-of-range readings."""
    return alert_poller.start_polling_alerts(frequency)

def stop_polling_alerts():
    """Stop the alert polling service."""
    return alert_poller.stop_polling_alerts()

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

def db_create_from_obd(data: QueryableAndWriteable, force: bool = False):
    """Attempt to write to the database table the latest reported value for the given type
    ## Parameters
     - data: The data type to request
     - force: If False, (default), do nothing and return None if command is not on
     the approved commands list. If True, skip this check. Set to True for custom commands
    ## Returns
    True if the new record was added successfully
    False if the write failed or the database connection was not open
    """
    return bc.db_create_from_obd(data, force)

def db_create(type: DBWriteable):
    """Attempt to write to the database table the value associated with the given type
    ## Returns
    True if the new record was added successfully
    False if the write failed or the database connection was not open
    """
    return bc.db_create(type)

def db_request_instant(type: DBWriteable):
    """Request the most recent value in the given type's table
    ## Returns
    The most recent value of the given type as a Quantity, or None if the read failed
    """
    return bc.db_read_instant(type)

def update_distance(speed_instant: DataTypes.Speed, time_interval: Q_):
    """Attempt to update the distance table using numerical differentiation
    ## Returns
    True if the new distance value was added successfully
    False if the write failed or the database connection was not open
    """
    return bc.update_distance(speed_instant, time_interval)

def request_historical_abs(type: DBWriteable, time_from: float, time_to: float):
    """Get one value within the absolute time range relative to Jan 1, 1970 (UNIX timestamp)
    ## Parameters
     - type: Type to query
     - time_from: Lower bound UNIX timestamp
     - time_to: Upper bound UNIX timestamp
    ## Returns
    A quantity of type
    or None, if the value could not be retrieved
    """
    return bc.request_historical_abs(type, time_from, time_to)
