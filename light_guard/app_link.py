"""Asks the app things for the page: its Storage Places, the sound, the Tap key.

One question and one answer, by UDP on this computer only. The other side is
connectors/Light_Guard_Link.py in the app. Nothing here can stop the light.
"""
import json
import socket
import threading
import time

APP_ADDRESS = ("127.0.0.1", 9011)
ASK_EVERY_S = 0.5
OLD_AFTER_S = 3.0           # an older answer says nothing about now
ANSWER_WITHIN_S = 1.0


class AppLink(threading.Thread):
    def __init__(self, address=APP_ADDRESS, held=lambda: False):
        super().__init__(daemon=True)
        self._address = address
        self._held = held           # Blackout or Plain light: the clock of a Cue List waits
        self._state = None
        self._state_time = 0.0

    def run(self):
        while True:
            self.ask()
            time.sleep(ASK_EVERY_S)

    def state(self):
        """What the app said last, or None if it does not answer now."""
        fresh = time.perf_counter() - self._state_time <= OLD_AFTER_S
        return self._state if fresh else None

    def ask(self, action=None, **payload):
        """Do an action in the app, or only read its state. None: no answer."""
        question = json.dumps({"sent": time.time(), "action": action, "payload": payload,
                               "held": self._held()})
        # A new socket each time, so that a late answer is never taken for this one.
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(ANSWER_WITHIN_S)
            try:
                sock.connect(self._address)
                sock.send(question.encode())
                answer = json.loads(sock.recv(65535))
                state, result = answer["state"], answer["result"]
            except (OSError, ValueError, KeyError, TypeError):
                return None
        self._state, self._state_time = state, time.perf_counter()
        return result
