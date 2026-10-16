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
    home_widget = ObjectProperty(None, allownone=True)

    def remove_setting(self):
        if self.home_widget is not None:
            home_screen = App.get_running_app().root.get_screen("home")
            home_screen.remove_home_widget(self.home_widget)
            self.home_widget = None
        if self.parent:
            self.parent.remove_widget(self)

    def on_spinner_text(self, text, values):
        if text not in values:
            return
        home_screen = App.get_running_app().root.get_screen("home")
        if self.home_widget is None:
            self.home_widget = home_screen.add_home_widget(text)
            self.ids.setting_row_label.text = text
        else:
            self.home_widget.text = text
            self.ids.setting_row_label.text = text

class HomeWidget(BoxLayout):
    text = StringProperty("")

class HomeScreen(Screen):
    def on_pre_enter(self, *args):
        self.ids.sidebar.width = dp(72)
        self.ids.settingsButton.opacity = 0
        self.ids.settingsButton.disabled = True
        self.ids.brightnessSlider.opacity = 0
        self.ids.brightnessSlider.disabled = True
        self.ids.brightnessSliderLabel.opacity = 0
        self.ids.brightnessSliderLabel.disabled = True

    def add_home_widget(self, text):
        widget = HomeWidget(text=text)
        self.ids.home_widget_list.add_widget(widget)
        return widget

    def remove_home_widget(self, widget):
        self.ids.home_widget_list.remove_widget(widget)

    def change_widget_size(self, widget):
        if widget.size_hint_x == 0.5:
            widget.size_hint_x = 0.8
        else:
            widget.size_hint_x = 0.5

    # TODO: Implement the turn_off method to control the device's power state
    def turn_off(self):
        pass

class SettingsScreen(Screen):
    def add_setting(self):
        self.ids.settings_list.add_widget(
            SettingRow()
        )

    # TODO: Implement the turn_off method to control the device's power state
    def turn_off(self):
        pass

class TunaCar(App):
    brightness = NumericProperty(5)

    def build(self):
        Builder.load_file("home.kv")
        Builder.load_file("settings.kv")

        sm = ScreenManager()
        sm.add_widget(HomeScreen(name='home'))
        sm.add_widget(SettingsScreen(name='settings'))
        return sm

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
