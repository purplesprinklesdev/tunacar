from types import SimpleNamespace
from unittest.mock import patch

from main import (
    BCodeView,
    BodySafetyWidget,
    ConnectivityWidget,
    DiagnosticsOverviewScreen,
    ElectronicComponentWidget,
    NetworkFaultsWidget,
    TunaCar,
    UCodesView,
    WidgetInfoPopup,
)
from kivy.metrics import dp
from src.data.UnitSystem import metric


Q_ = metric.Quantity


def test_body_widgets_are_available_to_the_body_settings_page():
    assert BCodeView.widget_types == {
        "Safety Systems": BodySafetyWidget,
        "Electronic Components": ElectronicComponentWidget,
    }


@patch("main.api.get_dtc", return_value=[])
def test_safety_widget_shows_ok_when_no_safety_dtcs_are_returned(mock_get_dtc):
    widget = BodySafetyWidget()

    widget.refresh_data()

    assert widget.safetyStat == "Safety Systems: OK"
    mock_get_dtc.assert_called_once()


@patch("main.api.get_dtc", return_value=[("B0001", "Airbag deployment control fault")])
def test_safety_widget_shows_malfunctioning_when_a_safety_dtc_is_returned(
    mock_get_dtc,
):
    widget = BodySafetyWidget()

    widget.refresh_data()

    assert widget.safetyStat == "Safety Systems: Malfunctioning"
    mock_get_dtc.assert_called_once()


@patch("main.api.get_dtc", return_value=None)
def test_safety_widget_shows_unavailable_when_dtc_request_fails(mock_get_dtc):
    widget = BodySafetyWidget()

    widget.refresh_data()

    assert widget.safetyStat == "Safety Systems: unavailable"
    mock_get_dtc.assert_called_once()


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


def test_widget_info_popup_opens_with_fixed_size_and_description():
    description = "Information about this widget."
    popup = WidgetInfoPopup(text=description)

    assert popup.text == description
    assert tuple(popup.size) == (dp(420), dp(220))
    assert popup.auto_dismiss is False

    with patch.object(WidgetInfoPopup, "open") as mock_open:
        TunaCar().show_widget_info(description)

    mock_open.assert_called_once()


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


@patch("main.api.get_dtc", return_value=[])
def test_body_diagnostics_show_each_safety_category_as_ok(mock_get_dtc):
    screen = DiagnosticsOverviewScreen(diagnostic_group="body_safety")

    screen.refresh_trouble_codes()
    screen.refresh_diagnostics()

    assert "Airbag systems: OK" in screen.trouble_codes_text
    assert "Seatbelt systems: OK" in screen.trouble_codes_text
    assert "Other restraint systems: OK" in screen.trouble_codes_text
    assert "generic OBD may not include these modules" in screen.trouble_codes_text
    mock_get_dtc.assert_called_once()


@patch(
    "main.api.get_dtc",
    return_value=[
        ("B0001", "Driver frontal stage 1 deployment control"),
        ("B0070", "Driver seatbelt pretensioner circuit"),
        ("B0080", "Occupant classification sensor circuit"),
        ("P0128", "Coolant thermostat"),
    ],
)
def test_body_safety_diagnostics_report_matching_airbag_and_seatbelt_dtcs(
    mock_get_dtc,
):
    screen = DiagnosticsOverviewScreen(diagnostic_group="body_safety")

    screen.refresh_trouble_codes()

    assert "Airbag systems: Malfunctioning" in screen.trouble_codes_text
    assert "  B0001: Driver frontal stage 1 deployment control" in screen.trouble_codes_text
    assert "Seatbelt systems: Malfunctioning" in screen.trouble_codes_text
    assert "  B0070: Driver seatbelt pretensioner circuit" in screen.trouble_codes_text
    assert "Other restraint systems: Malfunctioning" in screen.trouble_codes_text
    assert "  B0080: Occupant classification sensor circuit" in screen.trouble_codes_text
    assert "P0128" not in screen.trouble_codes_text
    mock_get_dtc.assert_called_once()


@patch("main.api.get_dtc", return_value=None)
def test_body_safety_diagnostics_report_unavailable_dtc_query(mock_get_dtc):
    screen = DiagnosticsOverviewScreen(diagnostic_group="body_safety")

    screen.refresh_trouble_codes()

    assert screen.trouble_codes_text == "Safety-system DTC status: unavailable"
    mock_get_dtc.assert_called_once()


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
        "fuel": ("Powertrain", "PCodes"),
        "transmission": ("Powertrain", "PCodes"),
        "drivetrain": ("Powertrain", "PCodes"),
        "speed": ("Powertrain", "PCodes"),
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
