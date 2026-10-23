import sqlite3

from pint import Quantity

from src.data.DataTypes import DBWriteable

_con = None

def db_create(record: DBWriteable) -> bool:
    if not db_connection_status():
        return False
    try:
        table_name = record.table
        val = record.quantity

        query = f"INSERT INTO {table_name} (value, timestamp) VALUES (?, DATETIME('now'))"
        cur = _con.cursor()
        cur.execute(query, (val,))
        _con.commit()
        return True
    except (sqlite3.Error, AttributeError):
        return False

# Read instantaenous value
def db_read_instant(record: DBWriteable):
    if not db_connection_status():
        return None
    cur = _con.cursor()
    res = cur.execute(f"SELECT * FROM {record.table} ORDER BY timestamp DESC LIMIT 1")
    return _row_to_quantity(res.fetchone())

def db_read_one_in_range(record: DBWriteable, lower_bound, upper_bound):
    if not db_connection_status():
        return None
    cur = _con.cursor()
    res = cur.execute(f"SELECT * FROM {record.table} WHERE timestamp BETWEEN {lower_bound} AND {upper_bound} LIMIT 1")
    return _row_to_quantity(res.fetchone())

def db_update():
    pass

def db_delete():
    pass

def db_connection_status() -> bool:
    return _con is not None

def db_open(db_path: str) -> bool:
    try:
        _con = sqlite3.connect(db_path)
        return True
    except sqlite3.Error:
        _con = None
        return False

def db_close():
    if db_connection_status():
        _con.close()
        _con = None

def _row_to_quantity(row: tuple):
    if not row or row[0] is None:
        return None
    return Quantity(row[0])