from types import SimpleNamespace
from unittest.mock import patch

from main import (
    BCodeView,
    BodySafetyWidget,
    ConnectivityWidget,
    DiagnosticsOverviewScreen,
    ElectronicComponentWidget,
    NetworkFaultsWidget,
    UCodesView,
)
from src.data.UnitSystem import metric


Q_ = metric.Quantity


def test_body_widgets_are_available_to_the_body_settings_page():
    assert BCodeView.widget_types == {
        "Safety Systems": BodySafetyWidget,
        "Electronic Components": ElectronicComponentWidget,
    }


def test_safety_widget_marks_module_dtc_data_as_pending():
    widget = BodySafetyWidget()

    widget.refresh_data()

    assert widget.safetyStat == "Airbag/seatbelt DTCs: support pending"


@patch("main.api.request_instant", return_value=Q_(20, "degree_Celsius"))
def test_electronic_component_widget_shows_ambient_temperature(mock_request):
    widget = ElectronicComponentWidget()

    widget.refresh_data()

    assert widget.ecStat == "Ambient temperature: 20.0 °C"
    mock_request.assert_called_once()


def test_network_widgets_are_available_to_the_network_settings_page():
    assert UCodesView.widget_types == {
        "Network Faults": NetworkFaultsWidget,
        "Connectivity": ConnectivityWidget,
    }


def test_network_fault_widget_marks_module_dtc_data_as_pending():
    widget = NetworkFaultsWidget()

    widget.refresh_data()

    assert widget.networkStat == "Network/module DTCs: support pending"


@patch("main.api.bt_connection_status", return_value=True)
@patch("main.api.request_instant", return_value=Q_(14.2, "volt"))
def test_connectivity_widget_shows_adapter_status_and_module_voltage(
    mock_request, mock_connection_status
):
    widget = ConnectivityWidget()

    widget.refresh_data()

    assert widget.connectivity == "OBD adapter: Connected\nECU voltage: 14.2 V"
    mock_connection_status.assert_called_once()
    mock_request.assert_called_once()


@patch("main.api.get_dtc")
def test_body_diagnostics_use_placeholder_until_module_dtc_support(mock_get_dtc):
    screen = DiagnosticsOverviewScreen(diagnostic_group="body_safety")

    screen.refresh_trouble_codes()
    screen.refresh_diagnostics()

    assert "module-specific DTC support pending" in screen.diagnostics_text
    assert "module-specific trouble codes are unavailable" in screen.trouble_codes_text.lower()
    mock_get_dtc.assert_not_called()


@patch("main.api.bt_connection_status", return_value=False)
@patch("main.api.request_instant", return_value=Q_(12.6, "volt"))
def test_network_diagnostics_show_connection_voltage_and_dtc_placeholder(
    mock_request, mock_connection_status
):
    screen = DiagnosticsOverviewScreen(diagnostic_group="network_connectivity")

    screen.refresh_diagnostics()
    screen.refresh_trouble_codes()

    assert "OBD adapter: Disconnected" in screen.diagnostics_text
    assert "Control module voltage: 12.6 V" in screen.diagnostics_text
    assert "module-specific DTC support pending" in screen.diagnostics_text
    assert "module-specific trouble codes are unavailable" in screen.trouble_codes_text.lower()
    mock_connection_status.assert_called_once()
    mock_request.assert_called_once()


def test_body_and_network_views_refresh_their_dynamic_widgets():
    class DynamicWidget:
        def __init__(self):
            self.refreshed_with = None

        def refresh_data(self, dt):
            self.refreshed_with = dt

    for view_type in (BCodeView, UCodesView):
        widget = DynamicWidget()
        view = SimpleNamespace(
            ids=SimpleNamespace(
                home_widget_list=SimpleNamespace(children=[widget])
            )
        )

        view_type.refresh_widgets(view, 0.5)

        assert widget.refreshed_with == 0.5


def test_diagnostics_return_to_their_own_parent_view():
    expected_routes = {
        "engine": ("Powertrain", "PCodes"),
        "emissions": ("Powertrain", "PCodes"),
        "transmission": ("Powertrain", "PCodes"),
        "drivetrain": ("Powertrain", "PCodes"),
        "brakes": ("Chassis", "CCodes"),
        "stability": ("Chassis", "CCodes"),
        "steering": ("Chassis", "CCodes"),
        "body_safety": ("Body and Comfort", "BCodes"),
        "body_electronics": ("Body and Comfort", "BCodes"),
        "network_faults": ("Network", "UCodes"),
        "network_connectivity": ("Network", "UCodes"),
    }

    for diagnostic_group, expected in expected_routes.items():
        screen = DiagnosticsOverviewScreen(diagnostic_group=diagnostic_group)
        assert (screen.parent_view_label, screen.parent_view_name) == expected


def test_diagnostics_reject_unknown_parent_route():
    import pytest

    with pytest.raises(ValueError, match="Unknown diagnostic group: unknown"):
        DiagnosticsOverviewScreen(diagnostic_group="unknown")
