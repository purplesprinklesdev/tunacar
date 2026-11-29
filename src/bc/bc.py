
import time

import pint

from src.data import DataTypes
from src.data.DataTypes import DBWriteable, OBDQueryable, QueryableAndWriteable
from src.data.UnitSystem import metric
from src.repository import BTRepository, DBRepository
from src.bc.runtime_tracker import runtime_tracker

FUZZ_FACTOR_SCALE = 0.8
Q_ = metric.Quantity

def request_instant(data: OBDQueryable, force: bool):
    if force is False and hasattr(data, 'force') and data.force:
        force = True

    return BTRepository.query(data, force)

def poll_engine_runtime():
    runtime = request_instant(DataTypes.RunTime())
    runtime_tracker.sample(runtime)
    return runtime

def get_engine_runtime_last_week():
    return runtime_tracker.get_last_week()

def finalize_engine_runtime():
    runtime = request_instant(DataTypes.RunTime())
    runtime_tracker.finalize(runtime)
    return get_engine_runtime_last_week()

def request_historical(data_type: DBWriteable, timescale: pint.Quantity, resolution: int, frequency: float):
    read_frequency = timescale.to("second").magnitude / resolution
    current = time.time()
    fuzz_factor = frequency * FUZZ_FACTOR_SCALE

    result = []
    for i in range(resolution):
       search_center = current - read_frequency * i
       upper_bound = search_center + fuzz_factor
       lower_bound = search_center - fuzz_factor

       result.append(DBRepository.db_read_one_in_range(data_type, lower_bound, upper_bound))

    return result

def request_historical_abs(data_type: DBWriteable, time_from: float, time_to: float):
    return DBRepository.db_read_one_in_range(data_type, time_from, time_to)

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

def db_create(type: DBWriteable):
    return DBRepository.db_create(type)

def db_create_from_obd(type: QueryableAndWriteable, force: bool):
    if force is False and hasattr(type, 'force') and type.force:
        force = True

    if (t := request_instant(type, force)) is not None:
        type.quantity = t
    else:
        return False

    return db_create(type)

def db_read_instant(type: DBWriteable):
    q = DBRepository.db_read_instant(type)
    if q is None or type.unit is None:
        return q
    else:
        return Q_(q.magnitude, type.unit)

def update_distance(speed_instant: DataTypes.Speed, time_interval: Q_):
    current = DataTypes.Distance()
    if (t := db_read_instant(current)) is not None:
        current.quantity = t
    else:
        current.quantity = Q_(0, current.unit)

    current.quantity += speed_instant.quantity * time_interval;

    return DBRepository.db_create(current)