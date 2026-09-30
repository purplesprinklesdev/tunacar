#!/usr/bin/env python
import sys
from kivy.app import App
from kivy.uix.widget import Widget

class PongGame(Widget):
    pass

class PongApp(App):
    def build(self):
        return PongGame()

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
        PongApp().run()
