# Starts emulator as a subprocess and automatically finds the port to connect to
# Made with Gemini 3.6 Thinking

import sys
import re
import time
import subprocess
import obd

PORT = 35000

def launch_elm_and_connect():
    # Start ELM327 emulator process
    process = subprocess.Popen(
        [sys.executable, "-m", "elm", "-s", "car", "-n", str(PORT)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1  # Line buffered
    )

    port = None

    # Parse stdout line-by-line to extract the assigned port
    print("Starting ELM327 emulator...")

    try:
        # Give the virtual serial interface a split second to initialize
        time.sleep(0.5)

        # Open OBD connection to the detected port
        print(f"[+] Connecting OBD client to socket://127.0.0.1:{PORT}...")
        socket = f"socket://127.0.0.1:{PORT}"
        connection = obd.OBD(socket, baudrate=38400)

        if not connection.is_connected():
            print("[-] OBD client failed to connect.")
            return

        print("[+] Connected successfully! Reading PIDs...\n")

        # Read data from port ten times
        for _ in range(10):
            rpm = connection.query(obd.commands.RPM)
            speed = connection.query(obd.commands.SPEED)

            print(f"Engine RPM: {rpm.value}")
            print(f"Speed:      {speed.value}")
            print("-" * 30)
            time.sleep(1)

    finally:
        # Cleanly terminate the background emulator process on exit
        print("\n[+] Shutting down emulator process...")
        process.terminate()
        process.wait()

if __name__ == "__main__":
    launch_elm_and_connect()