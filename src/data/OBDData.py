from typing import Protocol

class OBDData:
    def __init__(self, value, unit_system, units):
        self._value = value
        self._unit_system = unit_system
        self._units = units
    def convert_value(self, value, unit_system, units):
        __init__(value, unit_system, units)
    def get_value(self):
        return self._value
    def get_unit_system(self):
        return self._unit_system
    def get_units(self):
        return self._units

class OBDQueryable(Protocol):
    @abstractmethod
    def getId(self) -> str:
        raise NotImplementedError
    @abstractmethod
    def getMode(self) -> int:
        raise NotImplementedError
    @abstractmethod
    def getPID(self) -> int:
        raise NotImplementedError

class DBWriteable(Protocol):
    @abstractmethod
    def getTable(self) -> str:
        raise NotImplementedError
