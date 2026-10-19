from typing import Protocol

import obd
from obd import OBDCommand
from pint import Quantity

from .DBTable import DBTable


class OBDQueryable(Protocol):
    command: OBDCommand
    quantity: Quantity

class DBWriteable(Protocol):
    table: DBTable
    quantity: Quantity

class QueryableAndWriteable(Protocol):
    command: OBDCommand
    table: DBTable
    quantity: Quantity

class Speed:
    command = obd.commands.SPEED
    table = DBTable.MILEAGE
    quantity: Quantity

class RPM:
    command = obd.commands.RPM
    quantity: Quantity
