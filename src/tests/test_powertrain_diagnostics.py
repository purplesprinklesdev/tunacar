from types import SimpleNamespace
from unittest.mock import patch

from main import CodeView, DiagnosticsOverviewScreen, TransmissionWidget, format_obd_reading
from src.data.DataTypes import RPM
from src.data.UnitSystem import metric

Q_ = metric.Quantity


@patch("main.api.request_instant")
def test_format_obd_reading_converts_quantity(mock_request):
    mock_request.return_value = Q_(1200, "revolutions_per_minute")

    assert format_obd_reading(RPM, "rpm", "rpm") == "1200.0 rpm"
    mock_request.assert_called_once()


@patch("main.api.request_instant", return_value=None)
def test_format_obd_reading_reports_unsupported_data(mock_request):
    assert format_obd_reading(RPM, "rpm", "rpm") == "Unavailable"
    mock_request.assert_called_once()


def test_each_powertrain_category_has_an_overview():
    assert set(DiagnosticsOverviewScreen.diagnostic_readings) == {
        "engine",
        "emissions",
        "transmission",
        "drivetrain",
    }
    assert all(DiagnosticsOverviewScreen.diagnostic_readings.values())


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


@patch("main.api.request_instant")
def test_transmission_widget_displays_rpm_to_speed_ratio(mock_request):
    mock_request.side_effect = [
        Q_(1500, "rpm"),
        Q_(30, "kilometer / hour"),
    ]
    widget = TransmissionWidget()

    widget.refresh_data()

    assert widget.transmission == "RPM-to-speed ratio: 50.0 rpm/(km/h)"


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
