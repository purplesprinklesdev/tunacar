#!/usr/bin/env python
import sys
import time
import subprocess
import random # remove when we get actual data
from kivy.config import Config
Config.set('graphics', 'resizable', '0')
Config.set('graphics', 'width', '800')
Config.set('graphics', 'height', '480')
# from turtle import width
from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.lang import Builder
from kivy.uix.gridlayout import GridLayout
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.spinner import Spinner
from kivy.properties import NumericProperty, ObjectProperty, StringProperty, ListProperty
from kivy.clock import Clock
from kivy_garden.graph import Graph, LinePlot, ScatterPlot
from datetime import date, timedelta, datetime

# connecting to backend!
import os
from src import api, defaults
from src.data.DataTypes import FuelLevel
from src.data.DataTypes import Speed
from src.data.UnitSystem import metric
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), defaults.DB_PATH)
Q_ = metric.Quantity


Window.clearcolor = (0.9, 0.9, 0.9, 1)

emulator = None
debug = defaults.DEBUG_MODE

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

class FuelWidget(BoxLayout):
    text = StringProperty("")
    fuel_level = StringProperty("Fuel level unavailable")

    def refresh_data(self, dt=0):
        quantity = api.request_instant(FuelLevel())
        if quantity is None:
            self.fuel_level = "Fuel level unavailable"
            return
        self.fuel_level = f"Fuel level: {quantity.to('percent').magnitude:.1f}%"

class EnginePerformanceWidget(BoxLayout):
    text = StringProperty("")

class EmissionsWidget(BoxLayout):
    text = StringProperty("")

class TransmissionWidget(BoxLayout):
    text = StringProperty("")

class DriveTrainWidget(BoxLayout):
    text = StringProperty("")

class SpeedWidget(BoxLayout):
    text = StringProperty("")
    speed = StringProperty("Speed unavailable")

    def refresh_data(self, dt=0):
        quantity = api.request_instant(Speed())
        if quantity is None:
            self.speed = "Speed unavailable"
            return
        self.speed = f"Speed: {quantity.to('kilometer / hour').magnitude:.1f} km/h"

class PCodeView(CodeView):
    widget_types = {
        "Fuel": FuelWidget,
        "Engine Performance": EnginePerformanceWidget,
        "Emissions": EmissionsWidget,
        "Transmission": TransmissionWidget,
        "DriveTrain": DriveTrainWidget,
        "Speed": SpeedWidget
    }

    def on_enter(self, *args):
        self.refresh_fuel_widget()
        self._fuel_update_event = Clock.schedule_interval(
            self.refresh_fuel_widget, 1
        )
        self.refresh_speed_widget()
        self._speed_update_event = Clock.schedule_interval(
            self.refresh_speed_widget, 1
        )

    def on_leave(self, *args):
        if hasattr(self, "_fuel_update_event"):
            self._fuel_update_event.cancel()
        if hasattr(self, "_speed_update_event"):
            self._speed_update_event.cancel()

    def refresh_fuel_widget(self, dt=0):
        for widget in self.ids.home_widget_list.children:
            if isinstance(widget, FuelWidget):
                widget.refresh_data()

    def refresh_speed_widget(self, dt=0):
        for widget in self.ids.home_widget_list.children:
            if isinstance(widget, SpeedWidget):
                widget.refresh_data()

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
        api.start_polling(self.fuel, 30)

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
        self.fuel.quantity = api.request_instant(self.fuel)
        if self.fuel.quantity is None:
            return None
        return self.fuel.quantity.magnitude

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
        api.start_polling(self.speed)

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
        graph.x_tick_texts = [b[0] for b in buckets]
        self.points = points
        self.plot.points = points
        self.point_plot.points = points

    def read_speed_rate(self):
        self.speed.quantity = api.request_instant(self.speed)
        if self.speed.quantity is None:
            return None
        return self.speed.quantity.magnitude

class CCodeView(CodeView):
    pass

class BCodeView(CodeView):
    pass

class UCodesView(CodeView):
    pass


class SettingsScreen(Screen):
    # TODO: Implement the turn_off method to control the device's power state
    def turn_off(self):
        pass

class TunaCar(App):
    brightness = NumericProperty(5)

    def build(self):
        if not api.db_open(DB_PATH):
            print("WARNING: could not open database at", DB_PATH)
        if not api.bt_open(debug):
            print("WARNING: OBD connection already open or failed")

        Builder.load_file("home.kv")
        Builder.load_file("settings.kv")
        Builder.load_file("PCodes.kv")
        Builder.load_file("CCodes.kv")
        Builder.load_file("BCodes.kv")
        Builder.load_file("UCodes.kv")
        Builder.load_file("FuelGraph.kv")
        Builder.load_file("SpeedGraph.kv")

        sm = ScreenManager()
        sm.add_widget(HomeScreen(name='home'))
        sm.add_widget(SettingsScreen(name='settings'))
        sm.add_widget(PCodeView(name='PCodes'))
        sm.add_widget(CCodeView(name='CCodes'))
        sm.add_widget(BCodeView(name='BCodes'))
        sm.add_widget(UCodesView(name='UCodes'))
        sm.add_widget(FuelGraphView(name='FuelGraph'))
        sm.add_widget(SpeedGraphView(name='SpeedGraph'))
        return sm

    def on_stop(self):
        api.stop_polling(FuelLevel())
        api.stop_polling(Speed())
        api.bt_close()
        api.db_close()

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
        }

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
        emulator = launch_emulator()
        time.sleep(1) # give the emulator time to initialize
    try:
        TunaCar().run()
    finally:
        if debug and emulator != None:
            print("Shutting down debug emulator process...")
            emulator.terminate()
            emulator.wait()
