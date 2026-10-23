#!/usr/bin/env python
import sys
import random # remove when we get actual data
from kivy.config import Config
Config.set('graphics', 'resizable', '0')
Config.set('graphics', 'width', '800')
Config.set('graphics', 'height', '480')
from turtle import width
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
from kivy_garden.graph import Graph, LinePlot
from datetime import date, timedelta


Window.clearcolor = (0.9, 0.9, 0.9, 1)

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

class EnginePerformanceWidget(BoxLayout):
    text = StringProperty("")
    
class EmissionsWidget(BoxLayout):
    text = StringProperty("")

class TransmissionWidget(BoxLayout):
    text = StringProperty("")
    
class DriveTrainWidget(BoxLayout):
    text = StringProperty("")

class PCodeView(CodeView):
    widget_types = {
            "Fuel": FuelWidget,
            "Engine Performance": EnginePerformanceWidget,
            "Emissions": EmissionsWidget,
            "Transmission": TransmissionWidget,
            "DriveTrain": DriveTrainWidget
        }
    
    # def set_page_widget(self, current_widget, widget_name):
    #     widget_type = self.widget_types.get(widget_name)
    #     if widget_type is None:
    #         raise ValueError(f"Unknown home widget type: {widget_name}")

    #     if isinstance(current_widget, widget_type):
    #         current_widget.text = widget_name
    #         return current_widget

    #     if current_widget is not None:
    #         self.remove_page_widget(current_widget)

    #     widget = widget_type(text=widget_name)
    #     self.ids.home_widget_list.add_widget(widget)
    #     return widget

class TimeGraph(Graph):
    # text drawn under each x tick instead of the tick's number
    x_tick_texts = ListProperty([])

    def on_x_tick_texts(self, *args):
        if self._x_grid_label:
            self._redraw_size()

    def _update_labels(self):
        result = super()._update_labels()
        xlabels = self._x_grid_label
        texts = self.x_tick_texts
        # only swap the text in if Graph kept its tick labels (it blanks them on overlap)
        if self.x_grid_label and len(xlabels) == len(texts) and any(l.text for l in xlabels):
            for label, text in zip(xlabels, texts):
                center = label.x + label.width / 2.
                label.text = text
                label.texture_update()
                label.size = label.texture_size
                x = center - label.width / 2.
                # keep the first/last label inside the graph widget
                x = max(self.x + self.padding, min(x, self.right - self.padding - label.width))
                label.x = int(x)
        return result

class FuelGraphView(CodeView):
    time_unit = "Days"
    plot = None

    def on_kv_post(self, base_widget):
        super().on_kv_post(base_widget)
        self.points = []
        self.t = 0
        self.plot = LinePlot(color=[0.47, 0.69, 0.83, 1], line_width=2)
        self.ids.fuel_graph.add_plot(self.plot)
        self.load_history()
        self.refresh_graph()

    def on_enter(self, *args):
        self._update_event = Clock.schedule_interval(self.update_graph, 1)

    def on_leave(self, *args):
        self._update_event.cancel()

    def update_graph(self, dt):
        value = self.read_fuel_rate()
        self.t += 1
        # add the sample to today's running average
        today = date.today()
        total, count = self.daily.get(today, (0, 0))
        self.daily[today] = (total + value, count + 1)
        self.refresh_graph()

    def load_history(self):
        # IMPORT AACTUAL DATA HERE!
        today = date.today()
        self.daily = {}
        # month = 30 or 31 days
        # 7 * 31 = 217
        for i in range(1, 220):
            self.daily[today - timedelta(days=i)] = (random.uniform(0, 20), 1)

    def set_time_unit(self, unit):
        self.time_unit = unit
        # the spinner fires this while the kv is still loading before plot exists
        if self.plot is not None:
            self.refresh_graph()

    def get_buckets(self):
        today = date.today()
        buckets = []
        if self.time_unit == "Weeks":
            monday = today - timedelta(days=today.weekday())
            for i in range(6, -1, -1):
                start = monday - timedelta(weeks=i)
                buckets.append((f"{start.strftime('%a')} {start.month}/{start.day}",
                                start, start + timedelta(days=6)))
        elif self.time_unit == "Months":
            for i in range(6, -1, -1):
                year, month = divmod(today.year * 12 + today.month - 1 - i, 12)
                start = date(year, month + 1, 1)
                next_year, next_month = divmod(year * 12 + month + 1, 12)
                end = date(next_year, next_month + 1, 1) - timedelta(days=1)
                buckets.append((start.strftime('%b'), start, end))
        else:
            for i in range(6, -1, -1):
                day = today - timedelta(days=i)
                buckets.append((f"{day.strftime('%a')} {day.month}/{day.day}", day, day))
        return buckets

    def refresh_graph(self):
        buckets = self.get_buckets()
        points = []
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
        # x axis: 7 ticks (0-6), labelled with the bucket names
        self.ids.fuel_graph.x_tick_texts = [b[0] for b in buckets]
        self.points = points
        self.plot.points = points

    def read_fuel_rate(self):
        # IMPORT ACTUAL DATA
        return random.uniform(0, 20)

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
        Builder.load_file("home.kv")
        Builder.load_file("settings.kv")
        Builder.load_file("PCodes.kv")
        Builder.load_file("CCodes.kv")
        Builder.load_file("BCodes.kv")
        Builder.load_file("UCodes.kv")
        Builder.load_file("FuelGraph.kv")

        sm = ScreenManager()
        sm.add_widget(HomeScreen(name='home'))
        sm.add_widget(SettingsScreen(name='settings'))
        sm.add_widget(PCodeView(name='PCodes'))
        sm.add_widget(CCodeView(name='CCodes'))
        sm.add_widget(BCodeView(name='BCodes'))
        sm.add_widget(UCodesView(name='UCodes'))
        sm.add_widget(FuelGraphView(name='FuelGraph'))
        return sm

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
            ),
        }
        
        for panel, widget_names in defaults.items():
            for widget_name in widget_names:
                panel.add_setting(widget_name)

def helpMenu():
    return 'Test'

if len(sys.argv) > 1 and sys.argv[1].lower() == 'cli':
    print('')
    print('ENTERING CLI MODE')
    while True:
        user_in = input('Enter Command: ')
        user_args = user_in.split()
        if len(user_args) < 1:
            continue
        user_command = user_args[0]
        user_args.pop(0)

        match user_command.lower():
            case "q":
                break
            case "quit":
                break
            case "help":
                print(helpMenu())
                continue
            case _:
                print('Invalid command')
else:
    if __name__ == '__main__':
        TunaCar().run()
