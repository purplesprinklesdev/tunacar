import time
import random
from unittest.mock import MagicMock

# Try importing real Pint unit registry from obd if installed, otherwise mock it
try:
    from obd import Unit
except ImportError:
    class MockUnitRegistry:
        def __getattr__(self, name):
            return name
    Unit = MockUnitRegistry()


class MockOBDResponse:
    def __init__(self, command=None, value=None, message=None, is_null: bool = False):
        self.command = command
        self.value = value
        self.message = message if message is not None else []
        self.time = time.time()
        self._is_null = is_null or (value is None)

    def is_null(self) -> bool:
        """Returns True if the ECU returned no data or an invalid response."""
        return self._is_null

    def __str__(self):
        cmd_name = getattr(self.command, "name", "UNKNOWN")
        return f"[{cmd_name}] {self.value}"

    def __repr__(self):
        return self.__str__()


class MockOBD:
    """Simulates obd.OBD connection instance"""
    """A lot of these parameters are just here to mimic the real constructor but we can safely ignore them"""
    def __init__(self, portstr=None, baudrate=None, check_voltage=True, fast=True):
        self._connected = True
        # Custom state for dynamic testing
        self._mock_dtcs = [
            ("P0300", "Random/Multiple Cylinder Misfire Detected"),
            ("P0171", "System Too Lean (Bank 1)"),
        ]

    def is_connected(self) -> bool:
        return self._connected

    def close(self):
        self._connected = False

    def query(self, command, force=False) -> MockOBDResponse:
        if not self._connected:
            return MockOBDResponse(value=None, is_null=True)

        cmd_name = getattr(command, "name", str(command)).upper()

        # Route response generation based on command type
        if cmd_name == "RPM":
            # Return fluctuating value between 800 and 3500 RPM for UI testing
            rpm_val = random.randint(1500, 2800)
            return MockOBDResponse(value=rpm_val * getattr(Unit, "rpm", 1))

        elif cmd_name == "SPEED":
            speed_val = random.randint(45, 65)
            return MockOBDResponse(value=speed_val * getattr(Unit, "kph", 1))

        elif cmd_name in ("GET_DTC", "GET_CURRENT_DTC"):
            # GET_DTC returns list of (code, description) tuples
            return MockOBDResponse(value=self._mock_dtcs)

        elif cmd_name in ("CLEAR_DTC", "CLEAR_DTC_COMMAND"):
            # Clearing DTCs resets stored list and returns empty status
            self._mock_dtcs = []
            return MockOBDResponse(value=[])

        elif cmd_name == "COOLANT_TEMP":
            return MockOBDResponse(value=90 * getattr(Unit, "celsius", 1))

        # Unhandled commands return a null response
        return MockOBDResponse(value=None, is_null=True)