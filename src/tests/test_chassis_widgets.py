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

