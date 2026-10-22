#!/usr/bin/env python
import sys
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
from kivy.properties import NumericProperty, ObjectProperty, StringProperty

Window.clearcolor = (0.9, 0.9, 0.9, 1)

class SettingRow(BoxLayout):
    title = StringProperty("")
    page_name = StringProperty("home")
    page_widget = ObjectProperty(None, allownone=True)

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

class PCodeView(CodeView):
    pass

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

        sm = ScreenManager()
        sm.add_widget(HomeScreen(name='home'))
        sm.add_widget(SettingsScreen(name='settings'))
        sm.add_widget(PCodeView(name='PCodes'))
        sm.add_widget(CCodeView(name='CCodes'))
        sm.add_widget(BCodeView(name='BCodes'))
        sm.add_widget(UCodesView(name='UCodes'))
        return sm

    def on_start(self):
        home_settings = self.root.get_screen("settings").ids.home_settings_panel
        for widget_name in (
            "Powertrain and Engine",
            "Chassis and Dynamics",
            "Body and Comfort",
            "Network",
        ):
            home_settings.add_setting(widget_name)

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
