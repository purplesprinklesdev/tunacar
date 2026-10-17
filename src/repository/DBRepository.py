import sqlite3
from data.DataTypes import DBWriteable


class Repository:
    def __init__(self, db_path: str = "tunacar.db"):
        self.db_path = db_path

    def dbCreate(self, database: DBWriteable):
        con = sqlite3.connect(self.db_path)
        cur = con.cursor()
        cur.execute(f"CREATE TABLE {database.table}")

        # Return true/false for success/fail
        return True

    # Read instantaenous value
    def dbReadInstant(self, database: DBWriteable):
        con = sqlite3.connect(self.db_path)
        cur = con.cursor()
        res = cur.execute(f"SELECT * FROM {database.table} ORDER BY timestamp DESC LIMIT 1")
        return res.fetchone()

    def dbReadOneInRange(self, database: DBWriteable, upper_bound, lower_bound):
        con = sqlite3.connect(self.db_path)
        cur = con.cursor()
        res = cur.execute(f"SELECT * FROM {database.table} WHERE timestamp BETWEEN {lower_bound} AND {upper_bound} LIMIT 1")
        return res.fetchone()

    def dbUpdate():
        pass

    def dbDelete():
        pass

    def dbConnectionStatus():
        pass

    def dbOpen():
        pass

    def dbClose():
        pass