# Basic Check if the OBD II Bluetooth Transmitter is functional and the
# python-obd library can connect to it

import time

import obd

print("Please provide connection port:")

port = input()
socket = f"socket://127.0.0.1:{port}"
if port == '':
    connection = obd.OBD() # auto-connects to a car
else:
    connection = obd.OBD(socket, baudrate=38400) # port required for emulator to work

ports = obd.scan_serial()      # return list of valid USB or RF ports
print(ports)

cmd = obd.commands.SPEED

rpm_cmd = obd.commands.RPM

while True:
    response = connection.query(cmd)
    response_rpm = connection.query(rpm_cmd)

    print(response.value)
    if response.value is not None:
        print(response.value.to("mph"))
    print(response_rpm.value)
    print(' ')
    time.sleep(1)
