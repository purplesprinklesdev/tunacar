from types import SimpleNamespace
from unittest.mock import patch

from obd.OBDResponse import Status, StatusTest

from main import DiagnosticsOverviewScreen, format_diagnostic_value
from src.repository import BTRepository
from src.data.DataTypes import (
    AbsoluteLoad,
    DistanceSinceDTCClear,
    DistanceWMil,
    DriveCycleMonitorStatus,
    FuelPressure,
    FuelRate,
    FuelSystemStatus,
    IntakePressure,
    IntakeTemp,
    MonitorStatus,
    O2SensorsPresent,
    O2S1WRCurrent,
    O2S1WRVoltage,
    SupportedPIDsA,
    SupportedPIDsB,
    SupportedPIDsC,
    SupportedPIDsD,
)


def test_mode01_metrics_are_assigned_to_their_diagnostic_categories():
    categories = {
        group: {data_type for _, data_type, _, _ in readings}
        for group, readings in DiagnosticsOverviewScreen.diagnostic_readings.items()
    }

    assert {IntakePressure, IntakeTemp, AbsoluteLoad}.issubset(categories["engine"])
    assert {
        MonitorStatus,
        DriveCycleMonitorStatus,
        O2SensorsPresent,
        O2S1WRCurrent,
        O2S1WRVoltage,
    }.issubset(categories["emissions"])
    assert {FuelPressure, FuelRate}.issubset(categories["fuel"])
    assert {DistanceWMil, DistanceSinceDTCClear}.issubset(categories["speed"])
    assert {SupportedPIDsA, SupportedPIDsB, SupportedPIDsC, SupportedPIDsD}.issubset(
        categories["network_connectivity"]
    )


def test_supported_pid_bitmaps_render_as_pid_numbers():
    assert format_diagnostic_value(SupportedPIDsA, [True, False, True]) == "01, 03"
    assert format_diagnostic_value(SupportedPIDsB, [True]) == "21"


def test_monitor_status_renders_mil_dtcs_and_readiness():
    status = Status()
    status.MIL = True
    status.DTC_count = 2
    status.ignition_type = "Spark"
    status.Misfire = StatusTest("Misfire", available=True, complete=False)

    formatted = format_diagnostic_value(MonitorStatus, status)

    assert "MIL: on" in formatted
    assert "DTC count: 2" in formatted
    assert "Misfire: not ready" in formatted


def test_non_quantity_pid_values_are_displayable():
    assert format_diagnostic_value(O2SensorsPresent, ((), (True, False), (False, True))) == (
        "Bank 1: S1; Bank 2: S2"
    )
    assert format_diagnostic_value(FuelSystemStatus, ("Closed loop", "Open loop")) == (
        "Bank 1: Closed loop; Bank 2: Open loop"
    )


def test_extended_supported_pid_map_uses_pid_60():
    assert SupportedPIDsD.command.command == b"0160"
    assert SupportedPIDsD.command.pid == 0x60


def test_connection_registers_extended_supported_pid_query_when_available():
    class FakeConnection:
        def __init__(self):
            self.supported_commands = set()

        def is_connected(self):
            return True

        def supports(self, command):
            return True

        def query(self, command):
            return SimpleNamespace(value=[False] * 31 + [True])

    connection = FakeConnection()
    with (
        patch.object(BTRepository, "_con", None),
        patch.object(BTRepository.obd, "OBD", return_value=connection),
    ):
        assert BTRepository.bt_open(debug=True, port=0)

    assert SupportedPIDsD.command in connection.supported_commands
