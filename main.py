#!/usr/bin/env python
import sys
import time
import subprocess
import random # remove when we get actual data
import math
from kivy.config import Config
Config.set('graphics', 'resizable', '0')
Config.set('graphics', 'width', '800')
Config.set('graphics', 'height', '480')
# from turtle import width
# connecting to backend!
import os
from datetime import date, datetime, timedelta

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.graphics import Color, Ellipse, Line
from kivy.metrics import dp
from kivy.properties import (
    BooleanProperty,
    ListProperty,
    NumericProperty,
    ObjectProperty,
    StringProperty,
)
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.spinner import Spinner
from kivy.uix.widget import Widget
from kivy_garden.graph import Graph, LinePlot, ScatterPlot

from src import api, defaults
from src.data.Alert import AlertType
from src.data import DataTypes
from src.data.DataTypes import (
    MAF,
    O2B1S2,
    RPM,
    CatalystTempB1S1,
    CommandedEGR,
    ControlModuleVoltage,
    CoolantTemp,
    EGRError,
    EngineLoad,
    EvaporativePurge,
    FuelLevel,
    LongFuelTrim1,
    OilTemp,
    RelativeThrottlePos,
    ShortFuelTrim1,
    Speed,
    ThrottleActuator,
    ThrottlePos,
    ThrottlePosB,
    TimingAdvance,
)
from src.data.UnitSystem import metric

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), defaults.DB_PATH)
KV_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kv")
ICON_DIR = os.path.join(KV_DIR, "images")
Q_ = metric.Quantity

US_UNITS = {
    "degree_Celsius": ("degree_Fahrenheit", "°F"),
    "kilometer / hour": ("mile / hour", "mph"),
    "gram / second": ("pound / minute", "lb/min"),
    "meter / second ** 2": ("foot / second ** 2", "ft/s²"),
}

DB_UPDATE_FREQUENCY = Q_(5, 'sec')
DB_UPDATE_DATA_TYPES = [
    DataTypes.Speed,
    DataTypes.FuelLevel,
]

Window.clearcolor = (0.9, 0.9, 0.9, 1)

emulator = None
debug = defaults.DEBUG_MODE
emu_port = defaults.DEBUG_PORT


def get_display_unit(unit, unit_label):
    app = App.get_running_app()
    if app is not None and app.preferred_units == "US Customary":
        return US_UNITS.get(unit, (unit, unit_label))
    return unit, unit_label


def format_quantity(quantity, unit, unit_label):
    display_unit, display_label = get_display_unit(unit, unit_label)
    return f"{quantity.to(display_unit).magnitude:.1f} {display_label}"


def format_obd_reading(data_type, unit, unit_label):
    quantity = api.request_instant(data_type())
    if quantity is None:
        return "Unavailable"
    return format_quantity(quantity, unit, unit_label)


class SettingRow(BoxLayout):
    title = StringProperty("")
    page_name = StringProperty("home")
    page_widget = ObjectProperty(None, allownone=True)

    # editing settings to not be hardcoded anymore
    def on_kv_post(self, base_widget):
        super().on_kv_post(base_widget)
        self.update_options()

    def update_options(self):
        page = App.get_running_app().root.get_screen(self.page_name)
        self.ids.widget_spinner.values = list(page.widget_types.keys())

    def remove_setting(self):
        if self.page_widget is not None:
            page = App.get_running_app().root.get_screen(self.page_name)
            page.remove_page_widget(self.page_widget)
            self.page_widget = None
        if self.parent:
            self.parent.remove_widget(self)

    def on_spinner_text(self, text, values):
        if text not in values:
            return
        page = App.get_running_app().root.get_screen(self.page_name)
        self.page_widget = page.set_page_widget(self.page_widget, text)
        self.ids.setting_row_label.text = text

class WidgetSettingsPanel(BoxLayout):
    page_name = StringProperty("home")

    def add_setting(self, widget_name=None):
        row = SettingRow(page_name=self.page_name)
        self.ids.settings_list.add_widget(row)
        if widget_name is not None:
            row.ids.widget_spinner.text = widget_name
        return row

class HomeWidget(BoxLayout):
    text = StringProperty("")

class PCodeWidget(BoxLayout):
    text = StringProperty("")

class CCodeWidget(BoxLayout):
    text = StringProperty("")

class BCodeWidget(BoxLayout):
    text = StringProperty("")

class UCodeWidget(BoxLayout):
    text = StringProperty("")

class AlertsWidget(BoxLayout):
    # Alert Widgts bar on home Dashboard
    alert_count = NumericProperty(0)
    alert_text = StringProperty("No Alerts")

    green = [0.78, 0.93, 0.78, 1]
    yellow = [1, 0.95, 0.70, 1]
    red = [1, 0.78, 0.78, 1]

    alerts_bg_color = ListProperty(green)

    def on_alert_count(self, instance, alert_count):
        if alert_count == 0:
            self.alert_text = 'No Alerts'
            self.alerts_bg_color = self.green
        else:
            alerts = api.get_alerts()
            if alert_count == 1:
                name, _ = ALERT_INFO[alerts[0].data_type]
                self.alert_text = f'{name} Alert'
            elif alert_count == 2:
                name, _ = ALERT_INFO[alerts[0].data_type]
                self.alert_text = f'{name} and 1 more Alert'
            else:
                name, _ = ALERT_INFO[alerts[0].data_type]
                self.alert_text = f'{name} and {alert_count-1} more Alerts'

            if alert_count <= 3:
                self.alerts_bg_color = self.yellow
            else:
                self.alerts_bg_color = self.red


class NotificationWidget(BoxLayout):
    # notif alerts on Alerts screen
    metric = StringProperty("")
    status = StringProperty("")
    value_text = StringProperty("")
    safe_range_text = StringProperty("")
    time_text = StringProperty("")

    def set_alert(self, alert):
        name, units = ALERT_INFO[alert.data_type]
        self.metric = name

        if alert.safe_range is not None:
            if alert.value < alert.safe_range[0]:
                self.status = 'Dangerously Low'
            elif alert.value > alert.safe_range[1]:
                self.status = 'Dangerously High'

            low, high = alert.safe_range
            low_text = format_quantity(low, str(low.units), units)
            high_text = format_quantity(high, str(high.units), units)
            self.safe_range_text = f"{low_text} to {high_text}"

        if alert.value is not None:
            self.value_text = format_quantity(alert.value, str(alert.value.units), units)

        if alert.timestamp is not None:
            self.time_text = alert.timestamp.astimezone().strftime("%I:%M:%S %p")


class ThermometerWidget(BoxLayout):
    temperature_c = NumericProperty(0)
    minimum_c = NumericProperty(-40)
    maximum_c = NumericProperty(120)
    fill_fraction = NumericProperty(0)
    liquid_color = ListProperty([0.5, 0.5, 0.5, 1])
    temperature_text = StringProperty("Unavailable")

    def set_temperature(self, temperature_c, display_text=None):
        if temperature_c is None:
            self.temperature_text = "Unavailable"
            self.fill_fraction = 0
            self.liquid_color = [0.5, 0.5, 0.5, 1]
            return

        if self.maximum_c <= self.minimum_c:
            raise ValueError("maximum_c must be greater than minimum_c")

        self.temperature_c = float(temperature_c)
        fraction = (
            (self.temperature_c - self.minimum_c)
            / (self.maximum_c - self.minimum_c)
        )
        self.fill_fraction = max(0, min(1, fraction))
        self.temperature_text = display_text or f"{self.temperature_c:.1f} °C"

        if self.temperature_c > 0:
            self.liquid_color = [0.9, 0.1, 0.1, 1]
        elif self.temperature_c < 0:
            self.liquid_color = [0.1, 0.35, 0.9, 1]
        else:
            self.liquid_color = [0.5, 0.5, 0.5, 1]


class DialGaugeWidget(BoxLayout):
    title = StringProperty("Gauge")
    unit = StringProperty("")
    min_value = NumericProperty(0)
    max_value = NumericProperty(100)
    precision = NumericProperty(0)
    value = NumericProperty(0)
    value_text = StringProperty("Unavailable")
    available = BooleanProperty(False)
    needle_fraction = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        with self.canvas.before:
            Color(0.12, 0.14, 0.17, 1)
            self._face = Ellipse()

            Color(0.76, 0.79, 0.82, 1)
            self._face_outline = Line(points=[], close=True, width=dp(1))
            self._scale_arc = Line(points=[], width=dp(3))
            self._ticks = [
                Line(points=[], width=dp(1))
                for _ in range(11)
            ]

            self._needle_color = Color(0.95, 0.2, 0.16, 1)
            self._needle = Line(points=[], width=dp(3))
            self._hub = Ellipse()

        self.bind(
            pos=self._update_dial,
            size=self._update_dial,
            value=self._update_dial,
            min_value=self._update_dial,
            max_value=self._update_dial,
            available=self._update_dial,
        )
        self._update_dial()

    def set_reading(self, value):
        if self.max_value <= self.min_value:
            raise ValueError("max_value must be greater than min_value")

        if value is None:
            self.available = False
            self.value_text = "Unavailable"
            self._update_dial()
            return

        self.value = float(value)
        self.available = True
        formatted_value = f"{self.value:.{int(self.precision)}f}"
        self.value_text = (
            f"{formatted_value} {self.unit}" if self.unit else formatted_value
        )
        self._update_dial()

    def _update_dial(self, *_):
        radius = max(0, min(self.width, self.height) * 0.37)
        center_x = self.center_x
        center_y = self.y + self.height * 0.51

        self._face.pos = (center_x - radius, center_y - radius)
        self._face.size = (radius * 2, radius * 2)

        outline_points = []
        for index in range(65):
            angle = 2 * math.pi * index / 64
            outline_points.extend((
                center_x + radius * math.cos(angle),
                center_y + radius * math.sin(angle),
            ))
        self._face_outline.points = outline_points

        sweep_start = 225
        sweep_degrees = 270
        arc_radius = radius * 0.78
        arc_points = []
        for index in range(65):
            angle = math.radians(sweep_start + sweep_degrees * index / 64)
            arc_points.extend((
                center_x + arc_radius * math.cos(angle),
                center_y + arc_radius * math.sin(angle),
            ))
        self._scale_arc.points = arc_points

        for index, tick in enumerate(self._ticks):
            angle = math.radians(sweep_start + sweep_degrees * index / 10)
            outer_radius = radius * 0.9
            inner_radius = radius * (0.76 if index % 2 == 0 else 0.81)
            tick.points = [
                center_x + inner_radius * math.cos(angle),
                center_y + inner_radius * math.sin(angle),
                center_x + outer_radius * math.cos(angle),
                center_y + outer_radius * math.sin(angle),
            ]

        fraction = 0
        if self.max_value > self.min_value and self.available:
            fraction = (self.value - self.min_value) / (
                self.max_value - self.min_value
            )
        self.needle_fraction = max(0, min(1, fraction))
        needle_angle = math.radians(
            sweep_start + sweep_degrees * self.needle_fraction
        )
        needle_radius = radius * 0.68
        self._needle.points = [
            center_x,
            center_y,
            center_x + needle_radius * math.cos(needle_angle),
            center_y + needle_radius * math.sin(needle_angle),
        ]
        self._needle_color.rgba = (
            (0.95, 0.2, 0.16, 1) if self.available else (0.55, 0.58, 0.62, 1)
        )
        hub_radius = max(dp(4), radius * 0.08)
        self._hub.pos = (center_x - hub_radius, center_y - hub_radius)
        self._hub.size = (hub_radius * 2, hub_radius * 2)


DIAL_GAUGE_SPECS = {
    RPM: ("Engine speed", "rpm", "rpm", 0, 6000, 0),
    Speed: ("Speed", "kilometer / hour", "km/h", 0, 240, 0),
    FuelLevel: ("Fuel level", "percent", "%", 0, 100, 0),
    ControlModuleVoltage: ("Module voltage", "volt", "V", 0, 18, 1),
}


ALERT_INFO = {
    RPM: ("RPM", "rpm"),
    EngineLoad: ("Engine Load", "%"),
    CoolantTemp: ("Coolant Temperature", "°C"),
    FuelLevel: ("Fuel Level", "%"),
    OilTemp: ("Oil Temperature", "°C")
}



def update_dial_gauge(gauge, data_type, quantity):
    title, unit, unit_label, minimum, maximum, precision = (
        DIAL_GAUGE_SPECS[data_type]
    )
    display_unit, display_label = get_display_unit(unit, unit_label)
    if data_type is Speed and display_unit == "mile / hour":
        maximum = 150

    gauge.title = title
    gauge.unit = display_label
    gauge.min_value = minimum
    gauge.max_value = maximum
    gauge.precision = precision
    value = (
        quantity.to(display_unit).magnitude if quantity is not None else None
    )
    gauge.set_reading(value)

class WidgetInfoPopup(ModalView):
    text = StringProperty("")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.size = (dp(420), dp(220))
        self.auto_dismiss = False

class WidgetPage(Screen):
    widget_types = {
        "HomeWidget": HomeWidget,
        "Powertrain and Engine": PCodeWidget,
        "Chassis and Dynamics": CCodeWidget,
        "Body and Comfort": BCodeWidget,
        "Network": UCodeWidget,
    }

    def set_page_widget(self, current_widget, widget_name):
        widget_type = self.widget_types.get(widget_name)
        if widget_type is None:
            raise ValueError(f"Unknown home widget type: {widget_name}")

        if isinstance(current_widget, widget_type):
            current_widget.text = widget_name
            return current_widget

        if current_widget is not None:
            self.remove_page_widget(current_widget)

        widget = widget_type(text=widget_name)
        self.ids.home_widget_list.add_widget(widget)
        return widget

    def remove_page_widget(self, widget):
        self.ids.home_widget_list.remove_widget(widget)

class HomeScreen(WidgetPage):
    def on_pre_enter(self, *args):
        self.ids.sidebar.width = dp(72)
        self.ids.settingsButton.opacity = 0
        self.ids.settingsButton.disabled = True
        self.ids.brightnessSlider.opacity = 0
        self.ids.brightnessSlider.disabled = True
        self.ids.brightnessSliderLabel.opacity = 0
        self.ids.brightnessSliderLabel.disabled = True

    def change_widget_size(self, widget):
        if widget.size_hint_x == 0.5:
            widget.size_hint_x = 0.8
        else:
            widget.size_hint_x = 0.5

    # TODO: Implement the turn_off method to control the device's power state
    def turn_off(self):
        pass

class CodeView(WidgetPage):
    def on_pre_enter(self, *args):
        self.ids.sidebar.width = dp(72)
        self.ids.settingsButton.opacity = 0
        self.ids.settingsButton.disabled = True
        self.ids.brightnessSlider.opacity = 0
        self.ids.brightnessSlider.disabled = True
        self.ids.brightnessSliderLabel.opacity = 0
        self.ids.brightnessSliderLabel.disabled = True

    def turn_off(self):
        pass

def update_db(dt=0):
    for type in DB_UPDATE_DATA_TYPES:
        api.db_create_from_obd(type())

def update_distance(dt=0):
    speed = Speed()
    if (t := api.db_request_instant(speed)) is not None:
        speed.quantity = t
    else:
        speed.quantity = Q_(0, 'kilometer / hour')

    api.update_distance(speed, DB_UPDATE_FREQUENCY)

class LiveWidgetCodeView(CodeView):
    def on_enter(self, *args):
        self.refresh_widgets()
        self._widget_update_event = Clock.schedule_interval(
            self.refresh_widgets, 1
        )

    def on_leave(self, *args):
        if hasattr(self, "_widget_update_event"):
            self._widget_update_event.cancel()

    def refresh_widgets(self, dt=0):
        for widget in self.ids.home_widget_list.children:
            if hasattr(widget, "refresh_data"):
                widget.refresh_data(dt)

class FuelWidget(BoxLayout):
    text = StringProperty("")
    fuel_level = StringProperty("Fuel level unavailable")

    def refresh_data(self, dt=0):
        quantity = api.request_instant(FuelLevel())
        gauge = self.ids.get("fuel_gauge")
        if gauge is not None:
            update_dial_gauge(gauge, FuelLevel, quantity)
        if quantity is None:
            self.fuel_level = "Fuel level unavailable"
            return
        self.fuel_level = f"Fuel level: {quantity.to('percent').magnitude:.1f}%"

class EnginePerformanceWidget(BoxLayout):
    text = StringProperty("")
    engine_performance = StringProperty("Engine performance unavailable")

    def refresh_data(self, dt=0):
        quantity = api.request_instant(RPM())
        gauge = self.ids.get("rpm_gauge")
        if gauge is not None:
            update_dial_gauge(gauge, RPM, quantity)
        if quantity is None:
            self.engine_performance = "Engine speed unavailable"
            return
        self.engine_performance = (
            f"Engine speed: {format_quantity(quantity, 'rpm', 'rpm')}"
        )

class EmissionsWidget(BoxLayout):
    text = StringProperty("")
    emissions = StringProperty("Fuel trim unavailable")

    def refresh_data(self, dt=0):
        reading = format_obd_reading(ShortFuelTrim1, "percent", "%")
        self.emissions = (
            f"Short-term fuel trim: {reading}"
            if reading != "Unavailable" else "Fuel trim unavailable"
        )

class TransmissionWidget(BoxLayout):
    text = StringProperty("")
    transmission = StringProperty("RPM-to-speed ratio unavailable")

    def refresh_data(self, dt=0):
        engine_speed = api.request_instant(RPM())
        vehicle_speed = api.request_instant(Speed())
        rpm_gauge = self.ids.get("rpm_gauge")
        if rpm_gauge is not None:
            update_dial_gauge(rpm_gauge, RPM, engine_speed)
        speed_gauge = self.ids.get("speed_gauge")
        if speed_gauge is not None:
            update_dial_gauge(speed_gauge, Speed, vehicle_speed)
        if engine_speed is None or vehicle_speed is None:
            self.transmission = "RPM-to-speed ratio unavailable"
            return

        speed_kmh = vehicle_speed.to("kilometer / hour").magnitude
        if speed_kmh <= 0:
            self.transmission = "RPM-to-speed ratio: — (stopped)"
            return

        speed_unit, speed_label = get_display_unit("kilometer / hour", "km/h")
        speed = vehicle_speed.to(speed_unit).magnitude
        ratio = engine_speed.to("rpm").magnitude / speed
        self.transmission = f"RPM-to-speed ratio:\n {ratio:.1f} rpm/({speed_label})"

class DriveTrainWidget(BoxLayout):
    text = StringProperty("")
    drivetrain = StringProperty("Engine load unavailable")

    def refresh_data(self, dt=0):
        reading = format_obd_reading(EngineLoad, "percent", "%")
        self.drivetrain = (
            f"Engine load: {reading}" if reading != "Unavailable"
            else "Engine load unavailable"
        )

class SpeedWidget(BoxLayout):
    text = StringProperty("")
    speed = StringProperty("Speed unavailable")

    def refresh_data(self, dt=0):
        quantity = api.request_instant(Speed())
        gauge = self.ids.get("speed_gauge")
        if gauge is not None:
            update_dial_gauge(gauge, Speed, quantity)
        if quantity is None:
            self.speed = "Speed unavailable"
            return
        self.speed = f"Speed: {format_quantity(quantity, 'kilometer / hour', 'km/h')}"

class BrakeWidget(BoxLayout):
    text = StringProperty("")
    brakeStat = StringProperty("Sampling speed for deceleration...")

    def refresh_data(self, dt=0):
        speed = api.request_instant(Speed())
        if speed is None:
            self.brakeStat = "Deceleration unavailable"
            self._last_speed_mps = None
            self._last_speed_time = None
            return

        speed_mps = speed.to("meter / second").magnitude
        now = time.monotonic()
        previous_speed = getattr(self, "_last_speed_mps", None)
        previous_time = getattr(self, "_last_speed_time", None)
        self._last_speed_mps = speed_mps
        self._last_speed_time = now

        if previous_speed is None or previous_time is None:
            self.brakeStat = f"Sampling speed\nfor deceleration..."
        elif speed_mps <= 0:
            self.brakeStat = "Stopped"
        else:
            elapsed = now - previous_time
            if elapsed <= 0:
                self.brakeStat = f"Sampling speed\nfor deceleration..."
            elif speed_mps < previous_speed:
                deceleration = (previous_speed - speed_mps) / elapsed
                deceleration_quantity = Q_(
                    deceleration, "meter / second ** 2"
                )
                self.brakeStat = f"Estimated deceleration:\n" + format_quantity(
                    deceleration_quantity, "meter / second ** 2", "m/s²"
                )
            else:
                self.brakeStat = "No deceleration"

class StabilityAndTractionWidget(BoxLayout):
    text = StringProperty("")
    stabilityStat = StringProperty("Throttle/load unavailable")

    def refresh_data(self, dt=0):
        throttle = format_obd_reading(ThrottlePos, "percent", "%")
        engine_load = format_obd_reading(EngineLoad, "percent", "%")
        self.stabilityStat = (
            f"Throttle: {throttle}\nEngine load: {engine_load}"
        )

class SteeringAndSuspensionWidget(BoxLayout):
    text = StringProperty("")
    steeringStat = StringProperty("Steering/suspension data unavailable")

    def refresh_data(self, dt=0):
        categories = DiagnosticsOverviewScreen.classify_steering_suspension_dtcs(api.get_dtc())
        if categories is None:
            self.steeringStat = "Steering/suspension status: unavailable"
            return

        for category, codes in categories.items():
            self.steeringStat = "Systems Malfunctioning" if codes else "Systems OK"

class PCodeView(LiveWidgetCodeView):
    widget_types = {
        "Fuel": FuelWidget,
        "Engine Performance": EnginePerformanceWidget,
        "Emissions": EmissionsWidget,
        "Transmission": TransmissionWidget,
        "DriveTrain": DriveTrainWidget,
        "Speed": SpeedWidget
    }

class DiagnosticsOverviewScreen(CodeView):
    title = StringProperty("")
    diagnostic_group = StringProperty("")
    parent_view_label = StringProperty("Powertrain")
    parent_view_name = StringProperty("PCodes")
    diagnostics_text = StringProperty("")
    trouble_codes_text = StringProperty("Trouble codes: unavailable")

    diagnostic_parent_views = {
        "engine": ("Powertrain", "PCodes"),
        "emissions": ("Powertrain", "PCodes"),
        "transmission": ("Powertrain", "PCodes"),
        "drivetrain": ("Powertrain", "PCodes"),
        "brakes": ("Chassis", "CCodes"),
        "stability": ("Chassis", "CCodes"),
        "steering": ("Chassis", "CCodes"),
        "body_safety": ("Comfort", "BCodes"),
        "body_electronics": ("Comfort", "BCodes"),
        "network_faults": ("Network", "UCodes"),
        "network_connectivity": ("Network", "UCodes"),
    }

    def __init__(self, **kwargs):
        diagnostic_group = kwargs.get("diagnostic_group", "")
        if diagnostic_group:
            try:
                parent_label, parent_name = self.diagnostic_parent_views[
                    diagnostic_group
                ]
            except KeyError as error:
                raise ValueError(
                    f"Unknown diagnostic group: {diagnostic_group}"
                ) from error
            kwargs.setdefault("parent_view_label", parent_label)
            kwargs.setdefault("parent_view_name", parent_name)
        super().__init__(**kwargs)

    diagnostic_readings = {
        "engine": (
            ("Engine speed", RPM, "rpm", "rpm"),
            ("Calculated engine load", EngineLoad, "percent", "%"),
            ("Coolant temperature", CoolantTemp, "degree_Celsius", "°C"),
            ("Throttle position", ThrottlePos, "percent", "%"),
            ("Timing advance", TimingAdvance, "degree", "°"),
            ("Air flow", MAF, "gram / second", "g/s"),
        ),
        "emissions": (
            ("Short-term fuel trim, bank 1", ShortFuelTrim1, "percent", "%"),
            ("Long-term fuel trim, bank 1", LongFuelTrim1, "percent", "%"),
            ("Oxygen sensor, bank 1 sensor 2", O2B1S2, "volt", "V"),
            ("Catalyst temperature, bank 1 sensor 1", CatalystTempB1S1, "degree_Celsius", "°C"),
            ("Commanded EGR", CommandedEGR, "percent", "%"),
            ("EGR error", EGRError, "percent", "%"),
            ("Evaporative purge", EvaporativePurge, "percent", "%"),
        ),
        "transmission": (
            ("Vehicle speed", Speed, "kilometer / hour", "km/h"),
            ("Engine speed", RPM, "rpm", "rpm"),
            ("Calculated engine load", EngineLoad, "percent", "%"),
            ("Coolant temperature", CoolantTemp, "degree_Celsius", "°C"),
            ("Control module voltage", ControlModuleVoltage, "volt", "V"),
        ),
        "drivetrain": (
            ("Calculated engine load", EngineLoad, "percent", "%"),
            ("Engine speed", RPM, "rpm", "rpm"),
            ("Vehicle speed", Speed, "kilometer / hour", "km/h"),
            ("Throttle position", ThrottlePos, "percent", "%"),
            ("Air flow", MAF, "gram / second", "g/s"),
        ),
        "brakes": (
            ("Vehicle speed", Speed, "kilometer / hour", "km/h"),
            ("Throttle position", ThrottlePos, "percent", "%"),
            ("Calculated engine load", EngineLoad, "percent", "%"),
        ),
        "stability": (
            ("Vehicle speed", Speed, "kilometer / hour", "km/h"),
            ("Throttle position", ThrottlePos, "percent", "%"),
            ("Relative throttle position", RelativeThrottlePos, "percent", "%"),
            ("Throttle Position B", ThrottlePosB, "percent", "%"),
            ("Throttle Actuator Control", ThrottleActuator, "percent", "%"),
            ("Calculated engine load", EngineLoad, "percent", "%"),
        ),
        "steering": (
            ("Vehicle speed (context only)", Speed, "kilometer / hour", "km/h"),
            ("Throttle position", ThrottlePos, "percent", "%"),
            ("Relative throttle position", RelativeThrottlePos, "percent", "%"),
            ("Throttle Position B", ThrottlePosB, "percent", "%"),
            ("Throttle Actuator Control", ThrottleActuator, "percent", "%"),
        ),
        "network_connectivity": (
            ("Control module voltage", ControlModuleVoltage, "volt", "V"),
        ),
    }

    dtc_supported_groups = {"engine", "emissions", "transmission", "drivetrain", "stability", "network_connectivity"}

    def on_enter(self, *args):
        delay = self.manager.transition.duration + 0.05
        self._diagnostics_transition_event = Clock.schedule_once(
            self._refresh_after_transition, delay
        )

    def _refresh_after_transition(self, dt):
        self._diagnostics_transition_event = None
        if self.manager.current != self.name:
            return

        self.refresh_trouble_codes()
        self.refresh_diagnostics()
        self._diagnostics_update_event = Clock.schedule_interval(
            self.refresh_diagnostics, 1
        )

    def on_leave(self, *args):
        if self._diagnostics_transition_event is not None:
            self._diagnostics_transition_event.cancel()
            self._diagnostics_transition_event = None
        if hasattr(self, "_diagnostics_update_event"):
            self._diagnostics_update_event.cancel()

    def refresh_diagnostics(self, dt=0):
        readings = self.diagnostic_readings.get(self.diagnostic_group, ())
        lines = []
        gauge_readings = {}
        temperature = None
        temperature_label = None
        temperature_display = None

        for label, data_type, unit, unit_label in readings:
            quantity = api.request_instant(data_type())

            if quantity is None:
                reading = "Unavailable"
            else:
                reading = format_quantity(quantity, unit, unit_label)

            lines.append(f"{label}: {reading}")

            if data_type in DIAL_GAUGE_SPECS:
                gauge_readings[data_type] = quantity

            if unit == "degree_Celsius":
                temperature = quantity
                temperature_label = label
                temperature_display = reading

        if self.diagnostic_group == "network_connectivity":
            connection = "Connected" if api.bt_connection_status() else "Disconnected"
            lines.insert(0, f"OBD adapter: {connection}")

        self.diagnostics_text = "\n".join(lines)
        self._refresh_diagnostic_gauges(gauge_readings)

        thermometer = self.ids.get("thermometer")
        if thermometer is not None:
            has_temperature_stat = temperature_label is not None
            thermometer.opacity = 1 if has_temperature_stat else 0

            if has_temperature_stat:
                temperature_c = (
                    temperature.to("degree_Celsius").magnitude
                    if temperature is not None
                    else None
                )
                display_text = (
                    f"{temperature_label}\n{temperature_display}"
                    if temperature is not None
                    else None
                )
                thermometer.set_temperature(temperature_c, display_text)

    def _refresh_diagnostic_gauges(self, readings):
        gauge_container = self.ids.get("diagnostic_gauges")
        if gauge_container is None:
            return

        gauges = getattr(self, "_diagnostic_gauges", {})
        for data_type in tuple(gauges):
            if data_type not in readings:
                gauge_container.remove_widget(gauges.pop(data_type))

        for data_type, quantity in readings.items():
            gauge = gauges.get(data_type)
            if gauge is None:
                gauge = DialGaugeWidget()
                gauge.size_hint_y = None
                gauge.height = dp(190)
                gauges[data_type] = gauge
                gauge_container.add_widget(gauge)
            update_dial_gauge(gauge, data_type, quantity)

        self._diagnostic_gauges = gauges

    def refresh_trouble_codes(self):
        if self.diagnostic_group == "brakes":
            self.refresh_brake_trouble_codes()
            return
        if self.diagnostic_group == "body_safety":
            self.refresh_safety_system_trouble_codes()
            return
        if self.diagnostic_group == "steering":
            self.refresh_steering_suspension_trouble_codes()
            return
        if self.diagnostic_group == "body_electronics":
            self.refresh_body_electronics_trouble_codes()
            return
        if self.diagnostic_group == "network_faults":
            self.refresh_network_fault_trouble_codes()
            return

        if self.diagnostic_group not in self.dtc_supported_groups:
            self.trouble_codes_text = (
                "Module-specific trouble codes are unavailable "
                "until module DTC support is implemented"
            )
            return

        trouble_codes = api.get_dtc()
        if trouble_codes is None:
            self.trouble_codes_text = "Trouble codes: unavailable"
        elif not trouble_codes:
            self.trouble_codes_text = "No active trouble codes"
        else:
            self.trouble_codes_text = "Trouble codes:\n" + "\n".join(
                f"{code}: {message}" for code, message in trouble_codes
            )

    def refresh_brake_trouble_codes(self):
        trouble_codes = api.get_dtc()
        if trouble_codes is None:
            self.trouble_codes_text = "Brake-system DTCs: unavailable"
            return

        abs_codes = []
        fluid_codes = []
        for code, message in trouble_codes:
            normalized_code = str(code).strip().upper()
            normalized_message = str(message).strip()
            message_words = normalized_message.casefold().replace("-", " ")

            if (
                "abs" in message_words.split()
                or "anti lock" in message_words
                or "antilock" in message_words
            ):
                abs_codes.append((normalized_code, normalized_message))

            if normalized_code.startswith("C0049") or "brake fluid" in message_words:
                fluid_codes.append((normalized_code, normalized_message))

        if abs_codes:
            abs_status = "ABS status:\n" + "\n".join(
                f"{code}: {message}" for code, message in abs_codes
            )
        else:
            abs_status = (
                "ABS status: Working"
            )

        if fluid_codes:
            fluid_status = "Brake-fluid level:\n" + "\n".join(
                f"{code}: {message}" for code, message in fluid_codes
            )
        else:
            fluid_status = (
                "Brake-fluid level: OK"
            )

        self.trouble_codes_text = f"{abs_status}\n{fluid_status}"


    @staticmethod
    def classify_safety_system_dtcs(trouble_codes):
        if trouble_codes is None:
            return None

        categories = {
            "Airbag systems": [],
            "Seatbelt systems": [],
            "Other restraint systems": [],
        }
        for code, message in trouble_codes:
            normalized_message = (
                str(message).strip().casefold().replace("-", " ").replace("_", " ")
            )
            message_words = normalized_message.split()
            formatted_code = (str(code).strip(), str(message).strip())

            if any(
                term in normalized_message
                for term in (
                    "seatbelt",
                    "seat belt",
                    "pretensioner",
                    "pre tensioner",
                    "buckle",
                )
            ):
                categories["Seatbelt systems"].append(formatted_code)
            elif any(
                term in normalized_message
                for term in (
                    "airbag",
                    "air bag",
                    "supplemental restraint",
                    "squib",
                    "crash sensor",
                    "impact sensor",
                    "deployment control",
                )
            ) or "srs" in message_words:
                categories["Airbag systems"].append(formatted_code)
            elif any(
                term in normalized_message
                for term in (
                    "occupant",
                    "restraint",
                    "child seat",
                    "passenger detection",
                    "rollover",
                )
            ):
                categories["Other restraint systems"].append(formatted_code)

        return categories

    def refresh_safety_system_trouble_codes(self):
        categories = self.classify_safety_system_dtcs(api.get_dtc())
        if categories is None:
            self.trouble_codes_text = "Safety-system DTC status: unavailable"
            return

        lines = []
        for category, codes in categories.items():
            status = "Malfunctioning" if codes else "OK"
            lines.append(f"{category}: {status}")
            lines.extend(f"  {code}: {message}" for code, message in codes)
        self.trouble_codes_text = "\n".join(lines)

    @staticmethod
    def classify_steering_suspension_dtcs(trouble_codes):
        if trouble_codes is None:
            return None

        categories = {
            "Steering systems": [],
            "Suspension sensors/systems": [],
        }
        steering_terms = (
            "power steering",
            "electric power steering",
            "steering angle",
            "steering torque",
            "steering position",
            "steering sensor",
            "steering assist",
            "steering motor",
            "steering column",
        )
        suspension_terms = (
            "suspension",
            "ride height",
            "damper",
            "shock absorber",
            "wheel travel",
            "level control",
            "air suspension",
        )

        for code, message in trouble_codes:
            normalized_message = (
                str(message).strip().casefold().replace("-", " ").replace("_", " ")
            )
            formatted_code = (str(code).strip(), str(message).strip())

            if any(term in normalized_message for term in steering_terms):
                categories["Steering systems"].append(formatted_code)
            if any(term in normalized_message for term in suspension_terms):
                categories["Suspension sensors/systems"].append(formatted_code)

        return categories

    def refresh_steering_suspension_trouble_codes(self):
        categories = self.classify_steering_suspension_dtcs(api.get_dtc())
        if categories is None:
            self.trouble_codes_text = "Steering/suspension DTC status: unavailable"
            return

        lines = []
        for category, codes in categories.items():
            status = "Malfunctioning" if codes else "OK"
            lines.append(f"{category}: {status}")
            lines.extend(f"  {code}: {message}" for code, message in codes)
        self.trouble_codes_text = "\n".join(lines)

    @staticmethod
    def classify_body_electronics_dtcs(trouble_codes):
        if trouble_codes is None:
            return None

        categories = {
            "Body electronics": [],
            "Windows": [],
        }
        body_electronics_terms = (
            "body",
            "comfort module",
            "door",
            "window",
            "mirror",
            "seat",
            "lighting",
            "wiper",
        )
        window_terms = (
            "window",
            "window motor",
            "window regulator",
            "window switch",
        )

        for code, message in trouble_codes:
            normalized_message = (
                str(message).strip().casefold().replace("-", " ").replace("_", " ")
            )
            formatted_code = (str(code).strip(), str(message).strip())

            if any(term in normalized_message for term in body_electronics_terms):
                categories["Body electronics"].append(formatted_code)
            if any(term in normalized_message for term in window_terms):
                categories["Windows"].append(formatted_code)

        return categories

    def refresh_body_electronics_trouble_codes(self):
        categories = self.classify_body_electronics_dtcs(api.get_dtc())
        if categories is None:
            self.trouble_codes_text = f"Body electronics\nDTC status: unavailable"
            return

        lines = []
        for category, codes in categories.items():
            status = "Malfunctioning" if codes else "OK"
            lines.append(f"{category}: {status}")
            lines.extend(f"  {code}: {message}" for code, message in codes)
        self.trouble_codes_text = "\n".join(lines)

    @staticmethod
    def classify_network_fault_dtcs(trouble_codes):
        if trouble_codes is None:
            return None

        categories = {
            "Network faults": [],
        }
        network_fault_terms = (
            "network",
            "communication",
            "bus",
            "can",
            "lin",
        )

        for code, message in trouble_codes:
            normalized_message = (
                str(message).strip().casefold().replace("-", " ").replace("_", " ")
            )
            formatted_code = (str(code).strip(), str(message).strip())

            if any(term in normalized_message for term in network_fault_terms):
                categories["Network faults"].append(formatted_code)

        return categories

    def refresh_network_fault_trouble_codes(self):
        categories = self.classify_network_fault_dtcs(api.get_dtc())
        if categories is None:
            self.trouble_codes_text = "Network fault DTC status: unavailable"
            return

        lines = []
        for category, codes in categories.items():
            status = "Malfunctioning" if codes else "OK"
            lines.append(f"{category}: {status}")
            lines.extend(f"  {code}: {message}" for code, message in codes)
        self.trouble_codes_text = "\n".join(lines)


class TimeGraph(Graph):
    # text drawn under each x tick instead of the tick's number
    x_tick_texts = ListProperty([])
    # font size for the x tick labels ("" = use the graph's font_size)
    x_tick_font_size = StringProperty("")
    x_tick_angle = NumericProperty(0)

    def on_x_tick_texts(self, *args):
        if self._x_grid_label:
            self._redraw_size()

    def _update_labels(self):
        xlabels = self._x_grid_label

        for label in xlabels:
            label.font_size = self.x_tick_font_size or self.font_size
        result = super()._update_labels()
        texts = self.x_tick_texts
        # only swap the text in if Graph kept its tick labels (it blanks them on overlap)
        if self.x_grid_label and len(xlabels) == len(texts) and any(l.text for l in xlabels):
            one_line_height = xlabels[0].height
            tallest = 0
            for label, text in zip(xlabels, texts):
                center = label.x + label.width / 2.
                base_y = label.y
                label.angle = self.x_tick_angle
                label.halign = "center"
                label.text = text
                label.texture_update()
                label.size = label.texture_size
                if self.x_tick_angle:
                    foot_width, foot_height = label.height, label.width
                else:
                    foot_width, foot_height = label.width, label.height
                tallest = max(tallest, foot_height)
                # keep the first/last label inside the graph widget
                center = max(self.x + self.padding + foot_width / 2.,
                             min(center, self.right - self.padding - foot_width / 2.))
                label.x = int(center - label.width / 2.)
                label.y = int(base_y + (foot_height - label.height) / 2.)
            # two-line labels are taller so push the entire plot up
            if tallest > one_line_height:
                result = (result[0], result[1] + tallest - one_line_height,
                          result[2], result[3])
        return result

class FuelGraphView(CodeView):
    time_unit = "Day"
    plot = None

    def on_kv_post(self, base_widget):
        super().on_kv_post(base_widget)
        self.points = []
        self.t = 0
        self.plot = LinePlot(color=[0.47, 0.69, 0.83, 1], line_width=2)
        self.ids.fuel_graph.add_plot(self.plot)
        self.point_plot = ScatterPlot(color=[0.47, 0.69, 0.83, 1], point_size=5)
        self.ids.fuel_graph.add_plot(self.point_plot)
        self.fuel = FuelLevel()

    def on_enter(self, *args):
        self.load_history()
        self.refresh_graph()
        self._update_event = Clock.schedule_interval(self.update_graph, 1)

    def on_leave(self, *args):
        self._update_event.cancel()

    def update_graph(self, dt):
        value = self.read_fuel_rate()
        if value is None:
            return
        self.t += 1
        # add the sample to today's running average
        today = date.today()
        total, count = self.daily.get(today, (0, 0))
        self.daily[today] = (total + value, count + 1)
        # and to the current hour's running average
        this_hour = datetime.now().replace(minute=0, second=0, microsecond=0)
        total, count = self.hourly.get(this_hour, (0, 0))
        self.hourly[this_hour] = (total + value, count + 1)
        self.refresh_graph()

    def load_history(self):
        today = date.today()
        self.daily = {}
        # month = 30 or 31 days
        # 7 * 31 = 217
        daily_hist = api.request_historical(self.fuel, Q_(220, "day"), 220)
        for i in range(1, 220):
            if daily_hist[i] is not None:
                self.daily[today - timedelta(days=i)] = (daily_hist[i].magnitude, 1)
        # past hours (the current hour is the 24th tick)
        this_hour = datetime.now().replace(minute=0, second=0, microsecond=0)
        self.hourly = {}
        # request!
        hourly_hist = api.request_historical(self.fuel, Q_(24, "hour"), 24)
        for i in range(1, 24):
            if hourly_hist[i] is not None:
                self.hourly[this_hour - timedelta(hours=i)] = (hourly_hist[i].magnitude, 1)

    def set_time_unit(self, unit):
        self.time_unit = unit
        # the spinner fires this while the kv is still loading before plot exists
        if self.plot is not None:
            self.refresh_graph()

    def get_buckets(self):
        today = date.today()
        buckets = []
        # 30 ticks for the past 30 days
        for i in range(29 if self.time_unit == "Month" else 6, -1, -1):
            day = today - timedelta(days=i)
            buckets.append((f"{day.strftime('%a')}. {day.month}/{day.day}", day, day))
        return buckets

    def get_hour_buckets(self):
        # last tick is always the current hour/day - it will live update if you're looking at the screen and it changes between hours/days
        this_hour = datetime.now().replace(minute=0, second=0, microsecond=0)
        buckets = []
        for i in range(23, -1, -1):
            hour = this_hour - timedelta(hours=i)
            suffix = "AM" if hour.hour < 12 else "PM"
            buckets.append((f"{hour.hour % 12 or 12}\n{suffix}", hour))
        return buckets

    def refresh_graph(self):
        graph = self.ids.fuel_graph
        points = []
        if self.time_unit == "Day":
            # 24 ticks, each rep. an hour
            buckets = self.get_hour_buckets()
            for i, (label, hour) in enumerate(buckets):
                total, count = self.hourly.get(hour, (0, 0))
                if count:
                    points.append((i, total / count))
            graph.xmax = 23
            graph.x_tick_font_size = "9sp"
            graph.x_tick_angle = 0
        else:
            buckets = self.get_buckets()
            for i, (label, start, end) in enumerate(buckets):
                total = count = 0
                day = start
                while day <= end:
                    day_total, day_count = self.daily.get(day, (0, 0))
                    total += day_total
                    count += day_count
                    day += timedelta(days=1)
                if count:
                    points.append((i, total / count))
            # 7 ticks, each rep. a day
            graph.xmax = len(buckets) - 1
            graph.x_tick_font_size = "9sp" if self.time_unit == "Month" else ""
            graph.x_tick_angle = 90 if self.time_unit == "Month" else 0
        graph.x_tick_texts = [b[0] for b in buckets]
        self.points = points
        self.plot.points = points
        self.point_plot.points = points

    def read_fuel_rate(self):
        if (t := api.db_request_instant(self.fuel)) is not None:
            self.fuel.quantity = t
            return self.fuel.quantity.magnitude
        else:
            return None

class SpeedGraphView(CodeView):
    time_unit = "Day"
    plot = None

    def on_kv_post(self, base_widget):
        super().on_kv_post(base_widget)
        self.points = []
        self.t = 0
        self.plot = LinePlot(color=[0.47, 0.69, 0.83, 1], line_width=2)
        self.ids.speed_graph.add_plot(self.plot)
        self.point_plot = ScatterPlot(color=[0.47, 0.69, 0.83, 1], point_size=5)
        self.ids.speed_graph.add_plot(self.point_plot)
        self.speed = Speed()

    def on_enter(self, *args):
        self.load_history()
        self.refresh_graph()
        self._update_event = Clock.schedule_interval(self.update_graph, 1)

    def on_leave(self, *args):
        self._update_event.cancel()

    def update_graph(self, dt):
        value = self.read_speed_rate()
        if value is None:
            return
        self.t += 1
        # add the sample to today's running average
        today = date.today()
        total, count = self.daily.get(today, (0, 0))
        self.daily[today] = (total + value, count + 1)
        # and to the current hour's running average
        this_hour = datetime.now().replace(minute=0, second=0, microsecond=0)
        total, count = self.hourly.get(this_hour, (0, 0))
        self.hourly[this_hour] = (total + value, count + 1)
        self.refresh_graph()

    def load_history(self):
        today = date.today()
        self.daily = {}
        # month = 30 or 31 days
        # 7 * 31 = 217
        daily_hist = api.request_historical(self.speed, Q_(220, "day"), 220)
        for i in range(1, 220):
            if daily_hist[i] is not None:
                self.daily[today - timedelta(days=i)] = (daily_hist[i].magnitude, 1)
        # past hours (the current hour makes the 24th tick)
        this_hour = datetime.now().replace(minute=0, second=0, microsecond=0)
        self.hourly = {}
        hourly_hist = api.request_historical(self.speed, Q_(24, "hour"), 24)
        for i in range(1, 24):
            if hourly_hist[i] is not None:
                self.hourly[this_hour - timedelta(hours=i)] = (hourly_hist[i].magnitude, 1)

    def set_time_unit(self, unit):
        self.time_unit = unit
        # the spinner fires this while the kv is still loading before plot exists
        if self.plot is not None:
            self.refresh_graph()

    def get_buckets(self):
        today = date.today()
        buckets = []
        # 30 ticks for the past 30 days
        for i in range(29 if self.time_unit == "Month" else 6, -1, -1):
            day = today - timedelta(days=i)
            buckets.append((f"{day.strftime('%a')}. {day.month}/{day.day}", day, day))
        return buckets

    def get_hour_buckets(self):
        # last tick is always the current hour/day - it will live update if you're looking at the screen and it changes between hours/days
        this_hour = datetime.now().replace(minute=0, second=0, microsecond=0)
        buckets = []
        for i in range(23, -1, -1):
            hour = this_hour - timedelta(hours=i)
            suffix = "AM" if hour.hour < 12 else "PM"
            buckets.append((f"{hour.hour % 12 or 12}\n{suffix}", hour))
        return buckets

    def refresh_graph(self):
        graph = self.ids.speed_graph
        points = []
        if self.time_unit == "Day":
            # 24 ticks, each rep. an hour
            buckets = self.get_hour_buckets()
            for i, (label, hour) in enumerate(buckets):
                total, count = self.hourly.get(hour, (0, 0))
                if count:
                    points.append((i, total / count))
            graph.xmax = 23
            graph.x_tick_font_size = "9sp"
            graph.x_tick_angle = 0
        else:
            buckets = self.get_buckets()
            for i, (label, start, end) in enumerate(buckets):
                total = count = 0
                day = start
                while day <= end:
                    day_total, day_count = self.daily.get(day, (0, 0))
                    total += day_total
                    count += day_count
                    day += timedelta(days=1)
                if count:
                    points.append((i, total / count))
            # 7 ticks, each rep. a day
            graph.xmax = len(buckets) - 1
            graph.x_tick_font_size = "9sp" if self.time_unit == "Month" else ""
            graph.x_tick_angle = 90 if self.time_unit == "Month" else 0
        speed_unit, speed_label = get_display_unit("kilometer / hour", "km/h")
        points = [
            (x, Q_(speed, "kilometer / hour").to(speed_unit).magnitude)
            for x, speed in points
        ]
        graph.ylabel = f"Speed ({speed_label})"
        graph.ymax = 80 if speed_label == "mph" else 120
        graph.y_ticks_major = 10 if speed_label == "mph" else 20
        graph.x_tick_texts = [b[0] for b in buckets]
        self.points = points
        self.plot.points = points
        self.point_plot.points = points

    def read_speed_rate(self):
        if (t := api.db_request_instant(self.speed)) is not None:
            self.speed.quantity = t
            return self.speed.quantity.magnitude
        else:
            return None

class CCodeView(LiveWidgetCodeView):
    widget_types = {
        "Brake": BrakeWidget,
        "Stability and Traction": StabilityAndTractionWidget,
        "Steering and Suspension": SteeringAndSuspensionWidget
    }

class BodySafetyWidget(BoxLayout):
    text = StringProperty("")
    safetyStat = StringProperty("Safety Systems: unavailable")

    def refresh_data(self, dt=0):
        categories = DiagnosticsOverviewScreen.classify_safety_system_dtcs(
            api.get_dtc()
        )
        if categories is None:
            self.safetyStat = "Safety Systems: unavailable"
        elif any(categories.values()):
            self.safetyStat = "Safety Systems: Malfunctioning"
        else:
            self.safetyStat = "Safety Systems: OK"


class ElectronicComponentWidget(BoxLayout):
    text = StringProperty("")
    ecStat = StringProperty("")

    def refresh_data(self, dt=0):
        categories = DiagnosticsOverviewScreen.classify_body_electronics_dtcs(api.get_dtc())
        if categories is None:
            self.ecStat = "Body electronics DTC status: unavailable"
        elif any(categories.values()):
            self.ecStat = "Body electronics DTC status: Malfunctioning"
        else:
            self.ecStat = "Body electronics DTC status: OK"


class NetworkFaultsWidget(BoxLayout):
    text = StringProperty("")
    networkStat = StringProperty("")

    def refresh_data(self, dt=0):
        categories = DiagnosticsOverviewScreen.classify_network_fault_dtcs(api.get_dtc())
        if categories is None:
            self.networkStat = "Network fault DTC status: unavailable"
        elif any(categories.values()):
            self.networkStat = "Network fault DTC status: Malfunctioning"
        else:
            self.networkStat = "Network fault DTC status: OK"


class ConnectivityWidget(BoxLayout):
    text = StringProperty("")
    connectivity = StringProperty("Connection status unavailable")

    def refresh_data(self, dt=0):
        connection = "Connected" if api.bt_connection_status() else "Disconnected"
        voltage = format_obd_reading(ControlModuleVoltage, "volt", "V")
        self.connectivity = f"OBD adapter: {connection}\nECU voltage: {voltage}"


class BCodeView(LiveWidgetCodeView):
    widget_types = {
        "Safety Systems": BodySafetyWidget,
        "Electronic Components": ElectronicComponentWidget,
    }


class UCodesView(LiveWidgetCodeView):
    widget_types = {
        "Network Faults": NetworkFaultsWidget,
        "Connectivity": ConnectivityWidget,
    }


class SettingsScreen(Screen):
    # TODO: Implement the turn_off method to control the device's power state
    def turn_off(self):
        pass

class AlertsScreen(CodeView):

    def on_pre_enter(self, *args):
        super().on_pre_enter(*args)
        self.refresh_notifs()

    def on_enter(self, *args):
        self.refresh_notifs()
        self._home_alerts_update_event = Clock.schedule_interval(self.refresh_notifs, 1)

    def on_leave(self, *args):
        if hasattr(self, "_home_alerts_update_event"):
            self._home_alerts_update_event.cancel()

    def refresh_notifs(self, dt=0):
        alerts = api.get_alerts() # call the list of available alerts atm!
        container = self.ids.alerts_list
        container.clear_widgets() # remove all current notifs
        if not alerts:
            no_alerts_label = Label(text="No active alerts :)", font_size="16sp", color=(0,0,0,1), size_hint_y=None, height=dp(70))
            container.add_widget(no_alerts_label)
        else:
            for alert in alerts:
                widget = NotificationWidget()
                widget.set_alert(alert)
                container.add_widget(widget)



class TunaCar(App):
    brightness = NumericProperty(5)
    preferred_units = StringProperty("Metric")
    icon_dir = StringProperty(ICON_DIR)

    def show_widget_info(self, text):
        WidgetInfoPopup(text=text).open()

    def build(self):
        if not api.db_open(DB_PATH):
            print("WARNING: could not open database at", DB_PATH)
        if not api.bt_open(debug, emu_port):
            print("WARNING: OBD connection already open or failed")

        Builder.load_file(os.path.join(KV_DIR, "home.kv"))
        Builder.load_file(os.path.join(KV_DIR, "settings.kv"))
        Builder.load_file(os.path.join(KV_DIR, "code_pages", "powertrain.kv"))
        Builder.load_file(os.path.join(KV_DIR, "code_pages", "chassis.kv"))
        Builder.load_file(os.path.join(KV_DIR, "code_pages", "body.kv"))
        Builder.load_file(os.path.join(KV_DIR, "code_pages", "network.kv"))
        Builder.load_file(os.path.join(KV_DIR, "code_pages", "alerts.kv"))
        Builder.load_file(os.path.join(KV_DIR, "graphs", "fuel.kv"))
        Builder.load_file(os.path.join(KV_DIR, "graphs", "speed.kv"))

        sm = ScreenManager()
        sm.add_widget(HomeScreen(name='home'))
        sm.add_widget(SettingsScreen(name='settings'))
        sm.add_widget(PCodeView(name='PCodes'))
        sm.add_widget(CCodeView(name='CCodes'))
        sm.add_widget(BCodeView(name='BCodes'))
        sm.add_widget(UCodesView(name='UCodes'))
        sm.add_widget(FuelGraphView(name='FuelGraph'))
        sm.add_widget(SpeedGraphView(name='SpeedGraph'))
        sm.add_widget(AlertsScreen(name='alerts'))

        for screen_name, title, diagnostic_group in (
            (
                "EnginePerformanceDiagnostics",
                "Engine Performance",
                "engine",
            ),
            (
                "EmissionsDiagnostics",
                "Emissions",
                "emissions",
            ),
            (
                "TransmissionDiagnostics",
                "Transmission",
                "transmission",
            ),
            (
                "DrivetrainDiagnostics",
                "Drivetrain",
                "drivetrain",
            ),
            (
                "BrakeDiagnostics",
                "Brakes",
                "brakes",
            ),
            (
                "StabilityDiagnostics",
                "Stability and Traction",
                "stability",
            ),
            (
                "SteeringDiagnostics",
                "Steering and Suspension",
                "steering",
            ),
            (
                "BodySafetyDiagnostics",
                "Safety Systems",
                "body_safety",
            ),
            (
                "BodyElectronicsDiagnostics",
                "Body Electronics",
                "body_electronics",
            ),
            (
                "NetworkFaultsDiagnostics",
                "Network Faults",
                "network_faults",
            ),
            (
                "ConnectivityDiagnostics",
                "Connectivity",
                "network_connectivity",
            ),
        ):
            sm.add_widget(
                DiagnosticsOverviewScreen(
                    name=screen_name,
                    title=title,
                    diagnostic_group=diagnostic_group,
                )
            )
        return sm

    def on_stop(self):
        api.stop_polling_alerts()
        api.bt_close()
        api.db_close()
        self._db_update_event.cancel()
        self._dist_update_event.cancel()
        self._home_alerts_update_event.cancel()

    def refresh_home_alerts(self, dt=0):
        home = self.root.get_screen("home").ids.alerts_widget
        home.alert_count = len(api.get_alerts())

    def on_start(self):
        # grabs all ids from settings for each tab
        ids = self.root.get_screen("settings").ids

        defaults = {
            ids.home_settings_panel: (
                "Powertrain and Engine",
                "Chassis and Dynamics",
                "Body and Comfort",
                "Network",
            ),
            ids.powertrain_settings_panel: (
                "Fuel",
                "Engine Performance",
                "Emissions",
                "Transmission",
                "DriveTrain",
                "Speed"
            ),
            ids.chassis_settings_panel: (
                "Brake",
                "Stability and Traction",
                "Steering and Suspension",
            ),
            ids.body_settings_panel: (
                "Safety Systems",
                "Electronic Components",
            ),
            ids.network_settings_panel: (
                "Network Faults",
                "Connectivity",
            ),
        }

        self._db_update_event = Clock.schedule_interval(
            update_db, DB_UPDATE_FREQUENCY.magnitude
        )
        self._dist_update_event = Clock.schedule_interval(
            update_distance, DB_UPDATE_FREQUENCY.magnitude
        )

        api.start_polling_alerts()
        # controls the refresh_home_alerts to REFRESH/UPDATE every second once TunaCar starts
        self._home_alerts_update_event = Clock.schedule_interval(self.refresh_home_alerts, 1)


        for panel, widget_names in defaults.items():
            for widget_name in widget_names:
                panel.add_setting(widget_name)

def launch_emulator():
    # Start ELM327 emulator process
    print("Starting ELM327 emulator...")
    return subprocess.Popen(
        [sys.executable, "-m", "elm", "-s", "car", "-n", str(defaults.DEBUG_PORT)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1  # Line buffered
    )

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1].lower() == 'debug':
        print('ENTERING DEBUG MODE')
        debug = True
        if len(sys.argv) > 2 and sys.argv[2].isnumeric():
            emu_port = int(sys.argv[2])
        else:
            emulator = launch_emulator()
            time.sleep(1) # give the emulator time to initialize
    try:
        TunaCar().run()
    finally:
        if debug and emulator != None:
            print("Shutting down debug emulator process...")
            emulator.terminate()
            emulator.wait()
