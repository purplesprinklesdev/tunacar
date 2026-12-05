# TunaCar 

A vehicle’s OBD-II Port allows drivers to read error codes thrown by cars made in compliance (after 1996) as well as other diagnostic information. It plays a vital role in understanding the problems and failures that may have occurred to a vehicle. 

For drivers who wish to prevent technical problems with their car before they happen and save money on maintenance costs, our OBD-II monitoring device (TunaCar) will keep track of the state of the vehicle’s systems. Compared to typical OBD-II scanners that drivers use to read codes once a problem has already occurred, TunaCar will notify/warn drivers when there’s signs of a potential problem before it develops further. Use of our device and executing the app’s recommended preventative maintenance will save drivers money in the long term.

### Compatibility:
TunaCar was designed to run on Raspberry Pi OS. As such, all of its features are tested and working on that operating system, and the compatibility of all features is not necessarily guaranteed for other platforms.  
When running on a Raspberry Pi, TunaCar requires the Pi to have a touchscreen display and a Bluetooth module. During setup, a keyboard is required.

|  | Key Features | Brightness, Display Controls | ELM327 Emulator | OBD-II Bluetooth (vehicle connection) |
| :---- | ----- | ----- | ----- | ----- |
| **Raspberry Pi OS** | ✅ | ✅\* | ✅ | ✅† |
| **Other GNU/Linux** | ✅ | ✅\* | ✅ | ✅† |
| **Windows** | ✅ | ❌ | ✅ | ❓ |
| **MacOS** | ❓ | ❓ | ❓ | ❓ |

**Legend**

✅: This feature is working on this platform  
❌: This feature is not available on this platform  
❓: This feature is untested on this platform

† : Bluetooth feature may require setup. See the Bluetooth Setup section  
\* : Brightness and Display Control feature requires setup. See the Brightness, Display Control Setup section

### How to Run:  
Clone the [repository](https://github.com/purplesprinklesdev/tunacar)

If using Nix, run `nix develop`.  
Otherwise, ensure Python and Pip are installed and on the PATH.

Make a virtual environment: `python -m venv .venv`  
Activate it with `source .venv/bin/activate`

Install dependencies with `pip install -r requirements.txt`

Run the app with `./main.py` (Unix) or `python main.py` (Universal)

### CLI Options:  
Running with no options (`./main.py`) starts the app in Bluetooth Mode, where it will attempt to communicate with a paired OBD-II transmitter over Bluetooth.

Running with the debug option (`./main.py debug`) starts an ELM327 emulator in the background, providing the application with fake vehicle data.

Running with the debug option AND a TCP port number (`./main.py debug [PORT]`) makes the app attempt to connect with an *already running* ELM327 emulator. If your shell is in the python virtual environment, you should be able to run the emulator with `elm -n [PORT]`. The advantage of this option is the ability to manually configure the sets of fake vehicle data (scenarios) which the emulator will run. For more information, visit the [emulator’s documentation](https://github.com/Ircama/ELM327-emulator).

### Bluetooth Setup:  
Bluetooth OBD-II transmitters vary in terms of exact behavior, but the one used for development and testing (VEEPEAK OBDCheck VP11) requires some initial setup beyond what GUI Bluetooth managers can provide.

Bring the device you want to run TunaCar on into the vehicle, and start the vehicle. 

Enter `bluetoothctl`

Turn `scan on`. Wait for a device that calls itself something like “OBD-II” or your transmitter’s model name. Copy its MAC address. You can now turn `scan off`

Run `pair [MAC]`

Run `trust [MAC]`

Now the bluetooth transmitter is ready for a connection to your device. For some reason, when TunaCar attempts to connect with it, it will struggle to establish this connection. This is because python-obd, which we use to handle this connection, does not bind the Bluetooth connection to an rfcomm port correctly.

To resolve this, run `sudo rfcomm 0 [MAC] 1`

Now, if you run TunaCar in Bluetooth mode, it will correctly establish a connection with the transmitter, and you should see data coming in. If data is not showing up, at this point you can monitor the connection in a GUI Bluetooth manager. You should see that the transmitter device goes from “paired” to “connected” when TunaCar starts. If that doesn’t happen, then the rfcomm trick may have failed.

### Brightness, Display Control Setup:
Brightness and display adjustment works through editing the `/sys/class/backlight/` files. Therefore, it does not work on Windows. Even on UNIX-like systems, the user must be given the permission to write to these files in order for the feature to work.

Use sudo to write the following to `/etc/udev/rules.d/99-backlight.rules`:

SUBSYSTEM=="backlight", ACTION=="add", RUN+="/bin/chgrp video /sys/class/backlight/%k/brightness /sys/class/backlight/%k/bl\_power", RUN+="/bin/chmod g+w /sys/class/backlight/%k/brightness /sys/class/backlight/%k/bl\_power"

Then add your user to the video group: `sudo usermod -aG video $USER`  
And sign out and sign back in.

Now TunaCar should have permission to change the brightness of the backlight, meaning the brightness slider and power button should now work.

## Basic Function Walkthrough

### Settings:  
To access the settings from any page, tap the three line button in the top left top to expand the sidebar, then click on the button that says settings.  
From the settings page, there are a couple things that you can do:

1. From the general settings tab, you can change your unit preferences by interacting with the dropdown and changing the brightness with the slider.  
2. Using any of the other tabs, you can add widgets by clicking the add setting button and then selecting a type of widget from the dropdown in the newly created row on that page.  
3. You can change an existing widget to another widget by changing what is selected in their dropdown and you can delete them by selecting the X button for that row.

### Metric Pages:
These include the powertrain and engine, chassis and dynamics, body and comfort, and network pages. Each of these pages can be accessed from the dashboard by clicking on the name of the widget. Once you are on your desired page there are a number of things available to you:

1. There are more specific metric pages that can be accessed in the same way as before with the exception of some widget which have a graph label which will take you to the graph page on click and a data label that will display the metrics on click.  
2. The widgets will display important information about the subsection immediately and more details on the diagnostic page that can be reached by selecting those widgets.

### Tooltips and Alerts:
Every widget has a ? button that when clicked, displays information about what the widget is and how it can be useful.  
In addition, there are alerts that will pop up from the top of the screen if there are any metrics that are outside of safe ranges. Clicking on the alerts widget will take you to a screen that displays all of the current alerts created by metrics being outside their safe ranges.

### Maintenance:
The maintenance widget can be accessed like any of the metric pages but it displays a list of maintenance and when they were last performed, if at all. Mark that a maintenance has been performed by clicking the log service button. When maintenance needs to be performed again, an alert will be sent to the alerts page and will be removed if the log service button is clicked.

### DTC Page:  
The DTC page can be accessed like any of the metric pages but it displays a list of all of the DTCs currently being thrown by the car, a description of what each DTC is, and the ability to clear DTCs which will remove all of the listed DTCs.
