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
        res = cur.execute(
            f"""SELECT value FROM {record.table.value}
                WHERE CAST(strftime('%s', timestamp) AS REAL) BETWEEN ? AND ?
                ORDER BY ABS(CAST(strftime('%s', timestamp) AS REAL) - (? + ?) / 2)
                LIMIT 1""",
            (lower_bound, upper_bound, lower_bound, upper_bound),
        )
        return _row_to_quantity(res.fetchone())

def db_update():
    pass

def db_delete():
    pass

def db_runtime_save_active(started_at: float, duration: float) -> bool:
    with _con_lock:
        if not db_connection_status():
            return False
        if started_at < 0 or duration < 0:
            return False
        try:
            cur = _con.cursor()
            cur.execute("DELETE FROM engine_runtime WHERE state = 'active'")
            cur.execute(
                "INSERT INTO engine_runtime "
                "(state, started_at, ended_at, duration) "
                "VALUES ('active', ?, NULL, ?)",
                (started_at, duration),
            )
            _con.commit()
            return True
        except sqlite3.Error:
            return False

def db_runtime_finalize(started_at: float, duration: float, ended_at: float) -> bool:
    with _con_lock:
        if not db_connection_status():
            return False
        if started_at < 0 or duration < 0 or ended_at < started_at:
            return False
        try:
            cur = _con.cursor()
            cur.execute("DELETE FROM engine_runtime WHERE state = 'active'")
            cur.execute(
                "INSERT INTO engine_runtime "
                "(state, started_at, ended_at, duration) "
                "VALUES ('completed', ?, ?, ?)",
                (started_at, ended_at, duration),
            )
            _con.commit()
            return True
        except sqlite3.Error:
            return False

def db_runtime_read_active():
    with _con_lock:
        if not db_connection_status():
            return None
        cur = _con.cursor()
        row = cur.execute(
            "SELECT started_at, duration FROM engine_runtime "
            "WHERE state = 'active' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if row is None:
            return None
        return {"started_at": row[0], "duration": row[1]}

def db_runtime_read_completed_since(cutoff: float) -> list[dict]:
    with _con_lock:
        if not db_connection_status():
            return []
        cur = _con.cursor()
        rows = cur.execute(
            "SELECT started_at, ended_at, duration FROM engine_runtime "
            "WHERE state = 'completed' AND ended_at >= ? "
            "ORDER BY ended_at ASC",
            (cutoff,),
        ).fetchall()
        return [
            {"started_at": row[0], "ended_at": row[1], "duration": row[2]}
            for row in rows
        ]

def db_runtime_prune_before(cutoff: float) -> bool:
    with _con_lock:
        if not db_connection_status():
            return False
        try:
            cur = _con.cursor()
            cur.execute(
                "DELETE FROM engine_runtime "
                "WHERE state = 'completed' AND ended_at < ?",
                (cutoff,),
            )
            _con.commit()
            return True
        except sqlite3.Error:
            return False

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
                if table is DBTable.ENGINE_RUNTIME:
                    connection.execute(
                        "CREATE TABLE IF NOT EXISTS engine_runtime "
                        "(id INTEGER PRIMARY KEY, state TEXT NOT NULL "
                        "CHECK(state IN ('active', 'completed')), "
                        "started_at REAL NOT NULL, ended_at REAL, "
                        "duration REAL NOT NULL)"
                    )
                    continue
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
