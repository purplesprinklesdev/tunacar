# Manual Test of BTRepository Functionality on a vehicle

# Verify values using gauges in vehicle

import sys

from src import api
from src import defaults
from src.data import DataTypes
from repository import edited_BTRepository

datatypes = [ DataTypes.Speed, DataTypes.RPM, DataTypes.FuelLevel, DataTypes.AmbientAirTemp ]

print(
    "TEST 1 Direct Calls to BTRepository"
)

print(
    "TEST 1.1 Open Connection"
)

print(f"bt_connection_status() before Opening - Expected: False - Actual: {edited_BTRepository.bt_connection_status()}")
print(f"bt_open() return value - Expected: True - Actual: {edited_BTRepository.bt_open(True, defaults.DEBUG_PORT)}")
print(f"bt_connection_status() after Opening - Expected: True - Actual: {edited_BTRepository.bt_connection_status()}")

if edited_BTRepository.bt_connection_status() is False:
    sys.exit(1)

print(
    "TEST 1.2 Query Datatypes"
)

for type in datatypes:
    obj = type()
    obj.quantity = edited_BTRepository.query(obj)
    print(f"Query {type} - Actual: {obj.quantity}")

print(f"bt_close() return value - Expected: True - Actual: {edited_BTRepository.bt_close()}")
print(f"bt_connection_status() after Closing - Expected: False - Actual: {edited_BTRepository.bt_connection_status()}")

print(
    "TEST 2 Calls to API"
)

print(
    "TEST 2.1 Open Connection"
)

print(f"bt_connection_status() before Opening - Expected: False - Actual: {api.bt_connection_status()}")
print(f"bt_open() return value - Expected: True - Actual: {api.bt_open(True, defaults.DEBUG_PORT)}")
print(f"bt_connection_status() after Opening - Expected: True - Actual: {api.bt_connection_status()}")

if api.bt_connection_status() is False:
    sys.exit(1)

print(
    "TEST 2.2 Query Datatypes"
)

for type in datatypes:
    obj = type()
    obj.quantity = api.request_instant(obj)
    print(f"Query {type} - Actual: {obj.quantity}")

print(f"bt_close() return value - Expected: True - Actual: {api.bt_close()}")
print(f"bt_connection_status() after Closing - Expected: False - Actual: {api.bt_connection_status()}")
