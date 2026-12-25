"""python -m midi_out --list            the MIDI ports of this computer
python -m midi_out --port NAME        started by the app (connectors/Midi_beat.py), which writes one order per line:

    B number instant    beat `number` falls at `instant` (time.perf_counter(), the same clock in both programs)
    H                   no beat for now
    S                   the music stopped

The program ends when its input closes, so also when the app crashes.
"""
import argparse
import queue
import sys
import threading
import time

from midi_out.player import Player
from midi_out.port import PortError, open_port, port_names

NO_PORT = 3                 # exit code
SPIN_S = 0.0015             # the end of each wait is spent looking at the clock: sleeping is not exact enough
STEP_S = 0.004              # orders are read this often. Not queue.get(timeout=...): on Windows it wakes up to 16 ms late


def read(orders):
    for line in sys.stdin:
        orders.put(line.split())
    orders.put(None)


def obey(player, order):
    if order[0] == "B":
        player.beat(int(order[1]), float(order[2]))
    elif order[0] == "H":
        player.hold()
    elif order[0] == "S":
        player.stop()


def play(player):
    orders = queue.Queue()
    threading.Thread(target=read, args=(orders,), daemon=True).start()
    while True:
        due = player.due
        try:
            order = orders.get() if due is None else orders.get_nowait()
            if order is None:
                return
            if order:
                obey(player, order)
            continue
        except queue.Empty:
            pass
        wait = due - time.perf_counter() - SPIN_S
        if wait > 0:
            time.sleep(min(wait, STEP_S))
            continue
        while (now := time.perf_counter()) < due:
            time.sleep(0)
        player.run(now)


def main():
    parser = argparse.ArgumentParser(prog="python -m midi_out", description="Tells a lighting console the beat by MIDI")
    parser.add_argument("--list", action="store_true", help="show the MIDI ports and leave")
    parser.add_argument("--port", help="part of the name of the port")
    parser.add_argument("--channel", type=int, default=1, choices=range(1, 17), metavar="1-16")
    parser.add_argument("--note", type=int, default=60, choices=range(128), metavar="0-127")
    parser.add_argument("--clock", action="store_true", help="send the MIDI clock too")
    args = parser.parse_args()
    if not args.list and not args.port:
        parser.error("--list or --port NAME")
    if sys.platform == "win32":
        import ctypes
        ctypes.WinDLL("winmm").timeBeginPeriod(1)       # waits of 1 ms instead of 16
        system = ctypes.WinDLL("kernel32")
        system.GetCurrentThread.restype = system.GetCurrentProcess.restype = ctypes.c_void_p
        system.SetPriorityClass.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
        system.SetPriorityClass(system.GetCurrentProcess(), 0x80)   # high; asked here because python.exe of a venv keeps it to itself
        system.SetThreadPriority.argtypes = (ctypes.c_void_p, ctypes.c_int)
        system.SetThreadPriority(system.GetCurrentThread(), 15)     # time critical: before the other programs
    try:
        if args.list:
            print("\n".join(port_names()) or "No MIDI port")
            return 0
        player = Player(open_port(args.port), args.channel, args.note, args.clock)
    except PortError as error:
        print(error, file=sys.stderr)
        return NO_PORT
    try:
        play(player)
    except KeyboardInterrupt:
        pass
    except PortError as error:
        print(error, file=sys.stderr)
        return NO_PORT
    finally:
        try:
            player.close()
        except PortError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
