"""Asks the controller if it is there (ArtPoll) and listens to its answers.

Only the network cable and the controller are checked. Art-Net cannot tell if a
strip is plugged into the controller.

Art-Net(TM) Designed by and Copyright Artistic Licence Holdings Ltd
"""
ASK_EVERY_S = 2.5       # the specification asks for 2.5 to 3 s
GONE_AFTER_S = 7.5      # two questions without an answer
# Name, message type 0x2000 (low byte first), protocol 14, no option.
QUESTION = b"Art-Net\x00" + b"\x00\x20" + b"\x00\x0e" + b"\x00\x00"
ANSWER_START = b"Art-Net\x00" + b"\x00\x21"
MOST_FOUND = 100
MESSAGES_PER_STEP = 20  # a flood of messages must not stop the light


class ControllerAnswers:
    def __init__(self, sock, controller):
        self._sock = sock
        self._controller = controller
        self._first_question = None
        self._last_question = None
        self._last_answer = None
        self.found = {}         # every controller that answered: address, message

    def step(self, now):
        """Called after each picture. Never waits."""
        for _ in range(MESSAGES_PER_STEP):
            try:
                message, sender = self._sock.recvfrom(2048)
            except ConnectionError:     # Windows: an earlier message found nobody
                continue
            except OSError:             # nothing more to read
                break
            if message.startswith(ANSWER_START):
                if len(self.found) < MOST_FOUND:
                    self.found[sender[0]] = message
                if sender[0] == self._controller[0]:
                    self._last_answer = now
        if self._last_question is None or now - self._last_question >= ASK_EVERY_S:
            self._last_question = now
            if self._first_question is None:
                self._first_question = now
            try:
                self._sock.sendto(QUESTION, self._controller)
            except OSError:             # a cable was pulled: ask again later
                pass

    def answering(self, now):
        """True, False, or None while it is too early to know."""
        since = self._first_question if self._last_answer is None else self._last_answer
        if since is None:
            return None
        if now - since > GONE_AFTER_S:
            return False
        return None if self._last_answer is None else True
