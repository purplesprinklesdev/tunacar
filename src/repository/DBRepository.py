import sqlite3
import threading

from src.data.DataTypes import DBWriteable
from src.data.DBTable import DBTable
from src.data.UnitSystem import metric

_con = None
_con_lock = threading.RLock()

Q_ = metric.Quantity

def db_create(record: DBWriteable) -> bool:
    with _con_lock:
        if not db_connection_status():
            return False
        try:
            table_name = record.table.value
            val = record.quantity.magnitude

            query = f"INSERT INTO {table_name} (value, timestamp) VALUES (?, DATETIME('now'))"
            cur = _con.cursor()
            cur.execute(query, (val,))
            _con.commit()
            return True
        except (sqlite3.Error, AttributeError):
            return False

# Read instantaenous value
def db_read_instant(record: DBWriteable):
    with _con_lock:
        if not db_connection_status():
            return None
        cur = _con.cursor()
        res = cur.execute(f"SELECT value FROM {record.table.value} ORDER BY timestamp DESC LIMIT 1")
        return _row_to_quantity(res.fetchone())

def db_read_one_in_range(record: DBWriteable, lower_bound, upper_bound):
    with _con_lock:
        if not db_connection_status():
            return None
        cur = _con.cursor()
        lower_seconds = lower_bound.to("second").magnitude
        upper_seconds = upper_bound.to("second").magnitude
        res = cur.execute(
            f"""SELECT value FROM {record.table.value}
                WHERE CAST(strftime('%s', timestamp) AS REAL) BETWEEN ? AND ?
                ORDER BY ABS(CAST(strftime('%s', timestamp) AS REAL) - (? + ?) / 2)
                LIMIT 1""",
            (lower_seconds, upper_seconds, lower_seconds, upper_seconds),
        )
        return _row_to_quantity(res.fetchone())

def db_update():
    pass

def db_delete():
    pass

def db_connection_status() -> bool:
    with _con_lock:
        return _con is not None

def db_open(db_path: str) -> bool:
    global _con
    with _con_lock:
        connection = None
        try:
            connection = sqlite3.connect(db_path, check_same_thread=False)
            for table in DBTable:
                connection.execute(
                    f"CREATE TABLE IF NOT EXISTS {table.value} "
                    "(value REAL, timestamp TEXT)"
                )
            _con = connection
            return True
        except sqlite3.Error:
            if connection is not None:
                connection.close()
            _con = None
            return False

def db_close():
    global _con
    with _con_lock:
        if db_connection_status():
            _con.close()
            _con = None

def _row_to_quantity(row: tuple):
    if not row or row[0] is None:
        return None
    return Q_(row[0])
