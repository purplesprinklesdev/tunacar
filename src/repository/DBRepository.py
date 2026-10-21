import sqlite3
from pint import Quantity
from data.DataTypes import DBWriteable


class Repository:
    def __init__(self, db_path: str = "tunacar.db"):
        self.db_path = db_path
        self.con = None     # Will hold SQLite connection when dbOpen() is called

    def dbCreate(self, record: DBWriteable) -> bool:
        if not self.dbConnectionStatus():
            return False
        try:
            table_name = record.table
            val = str(record.quantity)  # Convert Quantity into storeable string

            query = f"INSERT INTO {table_name} (value, timestamp) VALUES (?, DATETIME('now'))"
            cur = self.con.cursor()
            cur.execute(query, (val,))
            self.con.commit()
            return True
        except (sqlite3.Error, AttributeError):
            return False

    def row_to_quantity(self, row: tuple):
        if not row or row[0] is None:
            return None
        return Quantity(row[0])

    # Read instantaenous value
    def dbReadInstant(self, record: DBWriteable):
        cur = self.con.cursor()
        res = cur.execute(f"SELECT * FROM {record.table} ORDER BY timestamp DESC LIMIT 1")
        return self.row_to_quantity(res.fetchone())

    def dbReadOneInRange(self, record: DBWriteable, upper_bound, lower_bound):
        cur = self.con.cursor()
        res = cur.execute(f"SELECT * FROM {record.table} WHERE timestamp BETWEEN {lower_bound} AND {upper_bound} LIMIT 1")
        return self.row_to_quantity(res.fetchone())

    def dbUpdate():
        pass

    def dbDelete():
        pass

    def dbConnectionStatus(self) -> bool:
        return self.con is not None

    def dbOpen(self) -> bool:
        try:
            self.con = sqlite3.connect(self.db_path)
            return True
        except sqlite3.Error:
            self.con = None
            return False

    def dbClose(self):
        if self.con:
            self.con.close()
            self.con = None