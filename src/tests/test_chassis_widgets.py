from types import SimpleNamespace
from unittest.mock import patch

from main import (
    BrakeWidget,
    CCodeView,
    DiagnosticsOverviewScreen,
    StabilityAndTractionWidget,
    SteeringAndSuspensionWidget,
)
from src.data.UnitSystem import metric

Q_ = metric.Quantity


@patch("main.api.request_instant")
@patch("main.time.monotonic", side_effect=[10.0, 11.0])
def test_brake_widget_estimates_deceleration_from_speed_samples(
    mock_monotonic, mock_request
):
    mock_request.side_effect = [
        Q_(36, "kilometer / hour"),
        Q_(18, "kilometer / hour"),
    ]
    widget = BrakeWidget()

    widget.refresh_data()
    widget.refresh_data()

    assert widget.brakeStat == "Estimated deceleration: 5.0 m/s²"


@patch("main.App.get_running_app", return_value=SimpleNamespace(preferred_units="Imperial"))
@patch("main.api.request_instant")
@patch("main.time.monotonic", side_effect=[10.0, 11.0])
def test_brake_widget_uses_imperial_deceleration(
    mock_monotonic, mock_request, mock_app
):
    mock_request.side_effect = [
        Q_(36, "kilometer / hour"),
        Q_(18, "kilometer / hour"),
    ]
    widget = BrakeWidget()

    widget.refresh_data()
    widget.refresh_data()

    assert widget.brakeStat == "Estimated deceleration: 16.4 ft/s²"


@patch("main.api.request_instant", return_value=None)
def test_brake_widget_reports_unavailable_speed(mock_request):
    widget = BrakeWidget()

    widget.refresh_data()

    assert widget.brakeStat == "Deceleration unavailable"


@patch("main.api.request_instant")
def test_stability_widget_shows_throttle_and_engine_load(mock_request):
    mock_request.side_effect = [
        Q_(25, "percent"),
        Q_(40, "percent"),
    ]
    widget = StabilityAndTractionWidget()

    widget.refresh_data()

    assert widget.stabilityStat == "Throttle: 25.0 %\nEngine load: 40.0 %"


def test_steering_widget_reports_unavailable_standard_obd_data():
    widget = SteeringAndSuspensionWidget()

    widget.refresh_data()

    assert widget.steeringStat == "No steering/suspension data in standard OBD-II"


def test_chassis_view_refreshes_dynamic_widgets():
    class DynamicWidget:
        def __init__(self):
            self.refreshed_with = None

        def refresh_data(self, dt):
            self.refreshed_with = dt

    widget = DynamicWidget()
    view = SimpleNamespace(
        ids=SimpleNamespace(home_widget_list=SimpleNamespace(children=[widget]))
    )

    CCodeView.refresh_widgets(view, 0.5)

    assert widget.refreshed_with == 0.5


def test_chassis_diagnostic_groups_are_available():
    assert {
        "brakes",
        "stability",
        "steering",
    }.issubset(DiagnosticsOverviewScreen.diagnostic_readings)


@patch(
    "main.api.get_dtc",
    return_value=[
        ("C0049", "Brake Fluid Level Sensor Circuit"),
        ("C0110", "ABS Pump Motor Circuit"),
        ("P0128", "Coolant thermostat"),
    ],
)
def test_brake_diagnostics_display_abs_and_brake_fluid_dtcs(mock_get_dtc):
    screen = DiagnosticsOverviewScreen(diagnostic_group="brakes")

    screen.refresh_trouble_codes()

    assert "C0110: ABS Pump Motor Circuit" in screen.trouble_codes_text
    assert "C0049: Brake Fluid Level Sensor Circuit" in screen.trouble_codes_text
    assert "P0128" not in screen.trouble_codes_text
    mock_get_dtc.assert_called_once()


@patch("main.api.get_dtc", return_value=[])
def test_brake_diagnostics_caveat_when_no_matching_dtcs_are_returned(mock_get_dtc):
    screen = DiagnosticsOverviewScreen(diagnostic_group="brakes")

    screen.refresh_trouble_codes()

    assert "generic query may not include ABS-module codes" in screen.trouble_codes_text
    assert "this query does not measure fluid level" in screen.trouble_codes_text


@patch("main.api.get_dtc", return_value=None)
def test_brake_diagnostics_report_unavailable_dtcs(mock_get_dtc):
    screen = DiagnosticsOverviewScreen(diagnostic_group="brakes")

    screen.refresh_trouble_codes()

    assert screen.trouble_codes_text == "Brake-system DTCs: unavailable"


@patch(
    "main.api.get_dtc",
    return_value=[
        ("C1234", "Power steering angle sensor circuit"),
        ("C2345", "Suspension ride height sensor fault"),
        ("P0128", "Coolant thermostat"),
    ],
)
def test_steering_diagnostics_separate_steering_and_suspension_dtcs(mock_get_dtc):
    screen = DiagnosticsOverviewScreen(diagnostic_group="steering")

    screen.refresh_trouble_codes()

    assert "Steering systems: Malfunctioning" in screen.trouble_codes_text
    assert "C1234: Power steering angle sensor circuit" in screen.trouble_codes_text
    assert "Suspension sensors/systems: Malfunctioning" in screen.trouble_codes_text
    assert "C2345: Suspension ride height sensor fault" in screen.trouble_codes_text
    assert "P0128" not in screen.trouble_codes_text
    mock_get_dtc.assert_called_once()


@patch("main.api.get_dtc", return_value=[])
def test_steering_diagnostics_show_ok_when_no_related_dtcs_are_returned(
    mock_get_dtc,
):
    screen = DiagnosticsOverviewScreen(diagnostic_group="steering")

    screen.refresh_trouble_codes()

    assert "Steering systems: OK" in screen.trouble_codes_text
    assert "Suspension sensors/systems: OK" in screen.trouble_codes_text
    assert "generic OBD may not include steering or suspension modules" in screen.trouble_codes_text
    mock_get_dtc.assert_called_once()


@patch("main.api.get_dtc", return_value=None)
def test_steering_diagnostics_show_unavailable_when_dtc_query_fails(mock_get_dtc):
    screen = DiagnosticsOverviewScreen(diagnostic_group="steering")

    screen.refresh_trouble_codes()

    assert screen.trouble_codes_text == "Steering/suspension DTC status: unavailable"
    mock_get_dtc.assert_called_once()
