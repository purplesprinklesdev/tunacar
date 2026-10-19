import sqlite3

from pint import Quantity

from data.DataTypes import DBWriteable

_con = None

def dbCreate(record: DBWriteable) -> bool:
    if not dbConnectionStatus():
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
def dbReadInstant(record: DBWriteable):
    if not dbConnectionStatus():
        return None
    cur = _con.cursor()
    res = cur.execute(f"SELECT * FROM {record.table} ORDER BY timestamp DESC LIMIT 1")
    return res.fetchone()

def dbReadOneInRange(record: DBWriteable, upper_bound, lower_bound):
    if not dbConnectionStatus():
        return None
    cur = _con.cursor()
    res = cur.execute(f"SELECT * FROM {record.table} WHERE timestamp BETWEEN {lower_bound} AND {upper_bound} LIMIT 1")
    return res.fetchone()

def dbUpdate():
    pass

def dbDelete():
    pass

def dbConnectionStatus() -> bool:
    return _con is not None

def dbOpen(db_path: str) -> bool:
    try:
        _con = sqlite3.connect(db_path)
        return True
    except sqlite3.Error:
        _con = None
        return False

def dbClose():
    if dbConnectionStatus():
        _con.close()
        _con = None
