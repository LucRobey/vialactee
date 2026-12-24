"""
connectors/Midi_beat.py - Tells the MIDI program (midi_out/) when the next beat falls.

The analyzer calls `tick` 60 times a second (`listener.on_tick`). Only what changed is written, by a thread of its own:
a MIDI program that hangs or a cable that is out never holds the lights. The program is started again when it ends.
"""
import logging
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("MIDI")

ROOT = Path(__file__).resolve().parents[1]
RETRY_S = 5.0
MOVED_S = 0.001             # a beat that moves less than this is not told again


class MidiBeat:
    def __init__(self, settings: Dict[str, Any], led_latency: float) -> None:
        """`settings`: the "midi" part of the configuration. `led_latency`: how early the app sends its own light."""
        self._command: List[str] = [sys.executable, "-m", "midi_out", "--port", str(settings["port"]),
                                    "--channel", str(int(settings.get("channel", 1))), "--note", str(int(settings.get("note", 60)))]
        if settings.get("clock", False):
            self._command.append("--clock")
        self._offset = float(led_latency) - float(settings.get("console_latency", 0.0))
        self._orders: "queue.Queue[Optional[str]]" = queue.Queue()
        self._number = 0
        self._told: Optional[float] = None          # the instant told for the next beat
        self._state = "S"                           # last order that was not a beat, "" once beats are told
        self._closing = False
        self._thread = threading.Thread(target=self._work, name="MidiBeat", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def tick(self, is_beat: bool, next_in: Optional[float], heard: bool) -> None:
        """After each analyzer tick. `next_in`: seconds until a light for the next beat must leave; None: no beat."""
        if is_beat:
            self._number += 1
            self._told = None
        state = "S" if not heard else ("H" if next_in is None else "")
        if state:
            if state != self._state:
                self._orders.put(state)
            self._told = None
        else:
            at = time.perf_counter() + next_in + self._offset
            if self._told is None or abs(at - self._told) > MOVED_S:
                self._orders.put(f"B {self._number + 1} {at:.6f}")
                self._told = at
        self._state = state

    def close(self) -> None:
        """Ends the note that is playing."""
        self._closing = True
        self._orders.put(None)
        if self._thread.is_alive():
            self._thread.join(timeout=2.0)

    def _work(self) -> None:
        problem = None
        while not self._closing:
            program = subprocess.Popen(self._command, cwd=ROOT, stdin=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                       creationflags=getattr(subprocess, "HIGH_PRIORITY_CLASS", 0))
            errors: List[str] = []
            listening = threading.Thread(target=lambda: errors.extend(program.stderr), daemon=True)
            listening.start()
            try:
                self._feed(program)
            except OSError:
                pass                                # the program has ended
            try:
                program.stdin.close()               # tells it to end
            except OSError:
                pass
            try:
                program.wait(timeout=1.0)
            except subprocess.TimeoutExpired:
                program.kill()
            listening.join(timeout=1.0)
            if self._closing:
                return
            reason = errors[-1].strip() if errors else f"The MIDI program ended with code {program.returncode}"
            if reason != problem:                   # the same problem comes back while a cable is out
                problem = reason
                logger.error("No MIDI, trying again every %d s: %s", RETRY_S, reason)
            time.sleep(RETRY_S)
            while not self._orders.empty():         # old beats
                self._closing = self._closing or self._orders.get() is None

    def _feed(self, program: Any) -> None:
        while program.poll() is None:
            try:
                order = self._orders.get(timeout=0.5)
            except queue.Empty:
                continue
            if order is None:
                return
            program.stdin.write(order + "\n")
            program.stdin.flush()
