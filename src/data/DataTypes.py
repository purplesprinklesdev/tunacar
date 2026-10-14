import obd

from obd import OBDCommand
from pint import Quantity
from typing import Protocol

from DBTable import DBTable


class OBDQueryable(Protocol):
    id: str
    command: OBDCommand
    quantity: Quantity

class DBWriteable(Protocol):
    table: DBTable
    quantity: Quantity

class Speed:
    id = "Speed"
    command = obd.commands.SPEED
    table = DBTable.MILEAGE
    quantity: Quantity

class RPM:
    id = "RPM"
    command = obd.commands.RPM
    quantity: Quantity
