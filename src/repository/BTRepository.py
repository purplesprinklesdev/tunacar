
from threading import Lock
from typing import Any

import obd

from src import defaults
from src.data.DataTypes import OBDQueryable, SupportedPIDsD
from src.data.DTCCommand import DTCCommand

_con = None

# Use a lock around every use of the OBD connection.
_con_lock = Lock()

def query(data: OBDQueryable, force: bool = False) -> Any | None:
    response = get_raw_response(data.command, force)
    if response is None or response.is_null():
        return None
    return response.value

def query_dtc(command: DTCCommand):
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

def get_raw_response(command: obd.OBDCommand, force: bool = False):
    with _con_lock:
        if bt_connection_status():
            return _con.query(command, force=force)
        else:
            return None

def bt_connection_status():
    if _con is None:
        return False
    return _con.is_connected()

def bt_open(debug: bool, port: int):
    global _con
    with _con_lock:
        if bt_connection_status():
            return False
        else:
            if debug:
                socket = f"socket://127.0.0.1:{port}"
                _con = obd.OBD(socket, baudrate=defaults.DEBUG_BAUDRATE)
            else:
                _con = obd.OBD()

            if bt_connection_status() and _con.supports(obd.commands.PIDS_C):
                pids_c = _con.query(obd.commands.PIDS_C)
                if pids_c.value is not None and pids_c.value[31]:
                    _con.supported_commands.add(SupportedPIDsD.command)

            return bt_connection_status()

def bt_close():
    global _con
    with _con_lock:
        if bt_connection_status():
            _con.close()
            _con = None
            return True
        else:
            return False
