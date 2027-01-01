"""Try the whole app by hand: double-click `try_the_app.bat`, or run

    python tools/try_app.py                 (the sound that this computer plays)
    python tools/try_app.py --live usb      (another input: computer, aux or usb)

It starts Light Guard with the engine, then opens the app in the browser. The light goes to the controller chosen
on the Sound and lamps page. Until one is chosen there, no lamp is reached: a simulated MADRIX NEBULA answers on
127.0.0.2, on this computer. The scenes, cues and chandeliers made here are kept in this folder for the next time.
Ctrl+C stops everything.
"""
import argparse
import json
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIMULATED_IP = "127.0.0.2"


def controller_in_use(config):
    """The address that Light Guard will use. A broken choice is told by Light Guard, which ignores it."""
    settings = json.loads((config / "light_guard.json").read_text(encoding="utf-8"))
    try:
        return json.loads((config / "patch.json").read_text(encoding="utf-8"))["controller_ip"]
    except (OSError, ValueError, KeyError, TypeError):
        return settings["controller_ip"]


def open_when_ready(address, light_guard):
    while light_guard.poll() is None:
        try:
            urllib.request.urlopen(address, timeout=1).close()
        except OSError:
            time.sleep(0.3)
        else:
            print(f"\nOpen in the browser: {address}\nThe PIN is written above. Ctrl+C stops everything.\n", flush=True)
            webbrowser.open(address)
            return


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--live", choices=("computer", "aux", "usb"), default="computer")
    chosen = parser.parse_args()
    settings = json.loads((ROOT / "config" / "light_guard.json").read_text(encoding="utf-8"))
    address = controller_in_use(ROOT / "config")
    print("The light goes to simulated lamps. Choose a controller on the Sound and lamps page." if address == SIMULATED_IP
          else f"THE LIGHT GOES TO THE REAL CONTROLLER {address}, chosen on the Sound and lamps page.", flush=True)
    with socket.socket() as line:
        if line.connect_ex(("127.0.0.1", settings["page_port"])) == 0:
            sys.exit("Light Guard is already running on this computer. Close it first, then start this again.")
    strips = subprocess.Popen([sys.executable, "tools/simulated_strips.py", "--no-browser"], cwd=ROOT,
                              stdout=subprocess.DEVNULL)
    light_guard = subprocess.Popen([sys.executable, "-m", "light_guard", "--app", "--live", chosen.live], cwd=ROOT)
    threading.Thread(target=open_when_ready, args=(f"http://127.0.0.1:{settings['page_port']}/app/", light_guard),
                     daemon=True).start()
    try:
        light_guard.wait()
    except KeyboardInterrupt:
        try:
            light_guard.wait(10)        # it got Ctrl+C too, and turns the lamps off
        except (KeyboardInterrupt, subprocess.TimeoutExpired):
            light_guard.terminate()
    finally:
        strips.terminate()


if __name__ == "__main__":
    main()
