
from threading import Lock

import obd

from src import defaults
from src.data.DataTypes import OBDQueryable
from src.data.DTCCommand import DTCCommand

_con = None

# EDIT: Added a lock around every use of the OBD connection. The alert poller
# now queries the car from a background thread, while the Kivy UI thread keeps
# querying it too (live widgets every 1s, the DB updater every 5s). obd.OBD is a
# synchronous connection: each query writes a command to the adapter and then
# reads back its reply. Without a lock, two threads could interleave on the
# same serial/socket connection and get each other's replies or garbled data.
# The lock makes queries take turns. It also stops bt_close() from closing the
# connection in the middle of another thread's query.
_con_lock = Lock()

def query(data: OBDQueryable):
    response = get_raw_response(data.command)
    if response is None or response.is_null():
        return None
    return response.value

def query_dtc(command: DTCCommand):
    # EDIT: Hold the connection lock for the status check and the query (see
    # _con_lock above).
    with _con_lock:
        if bt_connection_status():
            match command:
                case DTCCommand.GET_DTC:
                    response = _con.query(obd.commands.GET_DTC)
                    if response.is_null():
                        return None
                    return response.value
                case DTCCommand.CLEAR_DTC:
                    response = _con.query(obd.commands.CLEAR_DTC)
                    if response.is_null():
                        return None
                    return response.value
        else:
            return None

def get_raw_response(command: obd.OBDCommand):
    # EDIT: Hold the connection lock for the status check and the query, so the
    # connection can't be closed or used by another thread in between.
    with _con_lock:
        if bt_connection_status():
            return _con.query(command)
        else:
            return None

def bt_connection_status():
    # EDIT note: intentionally NOT locked. It only reads connection state, and
    # it's called from inside the locked functions above. threading.Lock isn't
    # re-entrant, so locking here too would deadlock them.
    if _con is None:
        return False
    return _con.is_connected()

def bt_open(debug: bool, port: int):
    global _con
    # EDIT: Lock while opening, so no query can run against a half-created
    # connection.
    with _con_lock:
        if bt_connection_status():
            return False
        else:
            if debug:
                socket = f"socket://127.0.0.1:{port}"
                _con = obd.OBD(socket, baudrate=defaults.DEBUG_BAUDRATE)
            else:
                _con = obd.OBD()
            return bt_connection_status()

def bt_close():
    global _con
    # EDIT: Lock while closing, so the connection isn't closed while the alert
    # poller (or the UI) is in the middle of a query.
    with _con_lock:
        if bt_connection_status():
            _con.close()
            _con = None
            return True
        else:
            return False
