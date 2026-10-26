
import obd

from src.data.DataTypes import OBDQueryable
from src.data.DTCCommand import DTCCommand

_con = None

def query(data: OBDQueryable):
    response = get_raw_response(data.command)
    if response is None or response.is_null():
        return None
    return response.value

def query_dtc(command: DTCCommand):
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
    if bt_connection_status():
        return _con.query(command)
    else:
        return None

def bt_connection_status():
    if _con is None:
        return False
    return _con.is_connected()

def bt_open():
    if bt_connection_status():
        return False
    else:
        _con = obd.OBD()
        return True

def bt_close():
    if bt_connection_status():
        _con.close()
        _con = None
        return True
    else:
        return False
