from types import SimpleNamespace
from unittest.mock import patch

from kivy.uix.gridlayout import GridLayout

from main import (
    CodeView,
    DialGaugeWidget,
    DiagnosticsOverviewScreen,
    EnginePerformanceWidget,
    FuelWidget,
    SpeedWidget,
    SpeedGraphView,
    TransmissionWidget,
    format_obd_reading,
)
from src.data.DataTypes import (
    ControlModuleVoltage,
    CoolantTemp,
    FuelLevel,
    MAF,
    RPM,
    Speed,
)
from src.data.UnitSystem import metric

Q_ = metric.Quantity


def test_dial_gauge_formats_reading_and_clamps_needle_to_scale():
    gauge = DialGaugeWidget(
        title="Speed",
        unit="mph",
        min_value=0,
        max_value=120,
    )

    gauge.set_reading(60)
    assert gauge.value_text == "60 mph"
    assert gauge.needle_fraction == 0.5
    assert gauge.available

    gauge.set_reading(150)
    assert gauge.needle_fraction == 1
    assert gauge.value_text == "150 mph"


def test_dial_gauge_shows_unavailable_reading():
    gauge = DialGaugeWidget(title="Fuel", unit="%")

    gauge.set_reading(50)
    gauge.set_reading(None)

    assert gauge.value_text == "Unavailable"
    assert gauge.needle_fraction == 0
    assert not gauge.available


def test_dial_gauge_rejects_invalid_scale():
    import pytest

    gauge = DialGaugeWidget(min_value=100, max_value=100)

    with pytest.raises(ValueError, match="max_value must be greater"):
        gauge.set_reading(50)


@patch("main.api.request_instant")
def test_fuel_widget_updates_its_gauge_from_live_fuel_level(mock_request):
    mock_request.return_value = Q_(42, "percent")
    widget = FuelWidget()
    widget.ids["fuel_gauge"] = DialGaugeWidget()

    widget.refresh_data()

    assert widget.ids.fuel_gauge.title == "Fuel level"
    assert widget.ids.fuel_gauge.value_text == "42 %"
    mock_request.assert_called_once()


@patch("main.api.request_instant", return_value=Q_(1800, "rpm"))
def test_engine_performance_widget_updates_rpm_gauge(mock_request):
    widget = EnginePerformanceWidget()
    widget.ids["rpm_gauge"] = DialGaugeWidget()

    widget.refresh_data()

    assert widget.ids.rpm_gauge.value_text == "1800 rpm"
    mock_request.assert_called_once()


@patch("main.api.request_instant", return_value=Q_(72, "kilometer / hour"))
def test_speed_widget_updates_speed_gauge(mock_request):
    widget = SpeedWidget()
    widget.ids["speed_gauge"] = DialGaugeWidget()

    widget.refresh_data()

    assert widget.ids.speed_gauge.value_text == "72 km/h"
    mock_request.assert_called_once()


@patch(
    "main.App.get_running_app",
    return_value=SimpleNamespace(preferred_units="US Customary"),
)
@patch("main.api.request_instant", return_value=Q_(100, "kilometer / hour"))
def test_speed_widget_gauge_uses_preferred_imperial_unit(mock_request, mock_app):
    widget = SpeedWidget()
    widget.ids["speed_gauge"] = DialGaugeWidget()

    widget.refresh_data()

    assert widget.ids.speed_gauge.unit == "mph"
    assert widget.ids.speed_gauge.max_value == 150
    assert widget.ids.speed_gauge.value_text == "62 mph"
    mock_request.assert_called_once()


@patch("main.api.request_instant")
def test_diagnostic_overview_adds_gauges_for_rpm_speed_and_voltage(mock_request):
    mock_request.side_effect = [
        Q_(50, "kilometer / hour"),
        Q_(1500, "rpm"),
        Q_(40, "percent"),
        Q_(90, "degree_Celsius"),
        Q_(14.2, "volt"),
        Q_(3600, "second"),
        Q_(1, "kilometer"),
        Q_(2, "kilometer"),
    ]
    screen = DiagnosticsOverviewScreen(diagnostic_group="transmission")
    screen.ids["diagnostic_gauges"] = GridLayout(cols=2)

    screen.refresh_diagnostics()

    gauges = screen._diagnostic_gauges
    assert set(gauges) == {Speed, RPM, ControlModuleVoltage}
    assert gauges[Speed].value_text == "50 km/h"
    assert gauges[RPM].value_text == "1500 rpm"
    assert gauges[ControlModuleVoltage].value_text == "14.2 V"
    assert mock_request.call_count == 8


@patch("main.api.bt_connection_status", return_value=False)
@patch("main.api.request_instant", return_value=None)
def test_diagnostic_groups_only_add_gauges_for_dial_suitable_readings(
    mock_request, mock_connection_status
):
    expected_gauges = {
        "engine": {RPM},
        "emissions": set(),
        "fuel": {FuelLevel},
        "transmission": {Speed, RPM, ControlModuleVoltage},
        "drivetrain": {Speed, RPM},
        "speed": {Speed},
        "brakes": {Speed},
        "stability": {Speed},
        "steering": {Speed},
        "network_connectivity": {ControlModuleVoltage},
        "body_safety": set(),
        "body_electronics": set(),
        "network_faults": set(),
    }

    for group, expected in expected_gauges.items():
        screen = DiagnosticsOverviewScreen(diagnostic_group=group)
        screen.ids["diagnostic_gauges"] = GridLayout(cols=2)

        screen.refresh_diagnostics()

        assert set(screen._diagnostic_gauges) == expected


@patch("main.api.request_instant")
def test_format_obd_reading_converts_quantity(mock_request):
    mock_request.return_value = Q_(1200, "revolutions_per_minute")

    assert format_obd_reading(RPM, "rpm", "rpm") == "1200.0 rpm"
    mock_request.assert_called_once()


@patch("main.api.request_instant", return_value=None)
def test_format_obd_reading_reports_unsupported_data(mock_request):
    assert format_obd_reading(RPM, "rpm", "rpm") == "Unavailable"
    mock_request.assert_called_once()


@patch("main.App.get_running_app", return_value=SimpleNamespace(preferred_units="Imperial"))
@patch("main.api.request_instant", return_value=Q_(20, "degree_Celsius"))
def test_format_obd_reading_uses_imperial_temperature(mock_request, mock_app):
    assert format_obd_reading(CoolantTemp, "degree_Celsius", "°C") == "68.0 °F"


@patch("main.App.get_running_app", return_value=SimpleNamespace(preferred_units="Imperial"))
@patch("main.api.request_instant", return_value=Q_(10, "gram / second"))
def test_format_obd_reading_uses_imperial_airflow(mock_request, mock_app):
    assert format_obd_reading(MAF, "gram / second", "g/s") == "1.3 lb/min"


@patch("main.App.get_running_app", return_value=SimpleNamespace(preferred_units="Imperial"))
@patch("main.api.request_instant", return_value=Q_(30, "kilometer / hour"))
def test_speed_widget_uses_imperial_units(mock_request, mock_app):
    widget = SpeedWidget()

    widget.refresh_data()

    assert widget.speed == "Speed: 18.6 mph"


@patch("main.App.get_running_app", return_value=SimpleNamespace(preferred_units="Imperial"))
def test_speed_graph_uses_imperial_units(mock_app):
    hour = object()
    graph = SimpleNamespace()
    view = SimpleNamespace(
        ids=SimpleNamespace(speed_graph=graph),
        time_unit="Day",
        hourly={hour: (30, 1)},
        get_hour_buckets=lambda: [("Now", hour)],
        plot=SimpleNamespace(points=[]),
        point_plot=SimpleNamespace(points=[]),
    )

    SpeedGraphView.refresh_graph(view)

    assert view.points == [(0, 18.64113576712002)]
    assert graph.ylabel == "Speed (mph)"
    assert graph.ymax == 80


def test_each_powertrain_category_has_an_overview():
    assert {
        "engine",
        "emissions",
        "fuel",
        "transmission",
        "drivetrain",
        "speed",
    }.issubset(DiagnosticsOverviewScreen.diagnostic_readings)
    assert all(DiagnosticsOverviewScreen.diagnostic_readings.values())


@patch("main.api.request_instant", return_value=None)
def test_unimplemented_chassis_readings_do_not_break_diagnostics_refresh(mock_request):
    expected_placeholders = {
        "brakes": "Brake pressure: unavailable",
        "steering": "Steering angle: unavailable",
    }

    for diagnostic_group, placeholder in expected_placeholders.items():
        screen = DiagnosticsOverviewScreen(diagnostic_group=diagnostic_group)

        screen.refresh_diagnostics()

        assert placeholder in screen.diagnostics_text


def test_diagnostics_pages_reuse_code_view_sidebar_behavior():
    assert issubclass(DiagnosticsOverviewScreen, CodeView)
    assert DiagnosticsOverviewScreen.on_pre_enter is CodeView.on_pre_enter


def test_diagnostics_page_collapses_sidebar_on_enter():
    screen = DiagnosticsOverviewScreen()
    screen.ids.update({
        "sidebar": SimpleNamespace(width=180),
        "settingsButton": SimpleNamespace(opacity=1, disabled=False),
        "brightnessSlider": SimpleNamespace(opacity=1, disabled=False),
        "brightnessSliderLabel": SimpleNamespace(opacity=1, disabled=False),
    })

    screen.on_pre_enter()

    assert screen.ids.sidebar.width == 72
    for widget_id in ("settingsButton", "brightnessSlider", "brightnessSliderLabel"):
        widget = screen.ids[widget_id]
        assert widget.opacity == 0
        assert widget.disabled


@patch("main.Clock.schedule_interval")
@patch("main.Clock.schedule_once")
@patch.object(DiagnosticsOverviewScreen, "refresh_diagnostics")
@patch.object(DiagnosticsOverviewScreen, "refresh_trouble_codes")
def test_diagnostics_reads_wait_until_transition_finishes(
    mock_refresh_codes,
    mock_refresh_diagnostics,
    mock_schedule_once,
    mock_schedule_interval,
):
    screen = DiagnosticsOverviewScreen(name="BrakeDiagnostics")
    screen.manager = SimpleNamespace(
        transition=SimpleNamespace(duration=0.4),
        current=screen.name,
    )

    screen.on_enter()

    mock_schedule_once.assert_called_once()
    callback, delay = mock_schedule_once.call_args.args
    assert delay == 0.45
    mock_refresh_codes.assert_not_called()
    mock_refresh_diagnostics.assert_not_called()

    callback(0)

    mock_refresh_codes.assert_called_once()
    mock_refresh_diagnostics.assert_called_once_with()
    mock_schedule_interval.assert_called_once_with(
        screen.refresh_diagnostics, 1
    )


@patch("main.api.request_instant")
def test_transmission_widget_displays_rpm_to_speed_ratio(mock_request):
    mock_request.side_effect = [
        Q_(1500, "rpm"),
        Q_(30, "kilometer / hour"),
    ]
    widget = TransmissionWidget()

    widget.refresh_data()

    assert widget.transmission == "RPM-to-speed ratio:\n 50.0 rpm/(km/h)"


@patch("main.App.get_running_app", return_value=SimpleNamespace(preferred_units="Imperial"))
@patch("main.api.request_instant")
def test_transmission_widget_uses_imperial_speed_in_ratio(mock_request, mock_app):
    mock_request.side_effect = [
        Q_(1500, "rpm"),
        Q_(30, "kilometer / hour"),
    ]
    widget = TransmissionWidget()

    widget.refresh_data()

    assert widget.transmission == "RPM-to-speed ratio:\n 80.5 rpm/(mph)"


@patch("main.api.request_instant")
def test_transmission_widget_shows_stopped_when_speed_is_zero(mock_request):
    mock_request.side_effect = [Q_(800, "rpm"), Q_(0, "kilometer / hour")]
    widget = TransmissionWidget()

    widget.refresh_data()

    assert widget.transmission == "RPM-to-speed ratio: — (stopped)"


@patch("main.api.request_instant", side_effect=[None, Q_(30, "kilometer / hour")])
def test_transmission_widget_reports_unavailable_reading(mock_request):
    widget = TransmissionWidget()

    widget.refresh_data()

    assert widget.transmission == "RPM-to-speed ratio unavailable"
