"""Starts the app, and starts it again when it stops or is stuck."""
import collections
import subprocess
import threading
import time

from light_guard import show_memory
from light_guard.process_tree import ProcessTree

STUCK_S = 2.0           # no picture for this long: the app is stuck
START_S = 30.0          # the first picture may take this long
STOPS_ALLOWED = 2       # one more within WINDOW_S and it stays on plain light
WINDOW_S = 300.0
LOOK_EVERY_S = 0.1
PAUSED_S = 1.0          # we were not running ourselves: the computer slept
OUTPUT_BYTES = 5_000_000


class AppKeeper(threading.Thread):
    """`last_picture()` gives the moment of the last picture, or None.

    `app_is_gone()` is called each time the app was killed or has ended.
    """

    def __init__(self, command, project, memory_folder, last_picture, app_is_gone):
        super().__init__(daemon=True)
        self.gave_up = False
        self.note = ""              # what happened last, for the screen
        self._command = command
        self._project = project
        self._folder = memory_folder
        self._last_picture = last_picture
        self._app_is_gone = app_is_gone
        self._app = None
        self._stops = collections.deque()
        self._alive_at = 0.0        # the last moment that counts as a sign of life
        self._playing = False
        self._restart_asked = threading.Event()
        self._stop_asked = threading.Event()

    # ---- from the keys -----------------------------------------------------------

    def restart(self):
        """The restart key: start the app now, and forget how often it stopped."""
        self.gave_up = False
        self._restart_asked.set()

    def wait_for_new_app(self):
        """The chandelier changed: the app starts itself again. Until then, no picture is no fault."""
        self._playing = False
        self._alive_at = time.perf_counter()

    def stop(self):
        self._stop_asked.set()
        self.join()

    # ---- the watch ---------------------------------------------------------------

    def run(self):
        try:
            self._start_app()
            before = time.perf_counter()
            while not self._stop_asked.wait(LOOK_EVERY_S):
                now = time.perf_counter()
                if now - before > PAUSED_S:
                    self._alive_at = now
                before = now
                try:
                    self._look(now)
                except Exception as error:      # stay here, for the restart key
                    self.gave_up = True
                    self.note = f"Cannot take care of the app: {error!r}"
        finally:
            self._kill_app()

    def _look(self, now):
        if self._restart_asked.is_set():
            self._restart_asked.clear()
            self._stops.clear()
            self.note = ""
            self._kill_app()
            self._start_app()
        elif self._app is not None:
            code = self._app.exit_code()
            if code is not None:
                self._app_ended(f"The app stopped (code {code})",
                                counts=code != show_memory.RESTART_CODE)
            elif self._is_stuck(now):
                self._app_was_stuck()

    def _is_stuck(self, now):
        picture = self._last_picture()
        if picture is not None and picture > self._alive_at:
            self._alive_at = picture
            self._playing = True
        return now - self._alive_at > (STUCK_S if self._playing else START_S)

    def _app_was_stuck(self):
        self._kill_app()            # first, or the name could still change
        effect = show_memory.running_effect(self._folder) if self._playing else ""
        if effect:
            show_memory.leave_out(self._folder, effect)
            self._app_ended(f"The effect {effect} was stuck and is left out")
        else:
            self._app_ended("The app was stuck")

    def _app_ended(self, why, counts=True):
        self._kill_app()
        now = time.perf_counter()
        self.note = f"{time.strftime('%H:%M:%S')}  {why}."
        if counts:
            self._stops.append(now)
            while self._stops[0] < now - WINDOW_S:
                self._stops.popleft()
        if len(self._stops) > STOPS_ALLOWED:
            self.gave_up = True
        else:
            self._start_app()

    # ---- the program ---------------------------------------------------------------

    def _start_app(self):
        self.gave_up = False
        self._playing = False
        self._alive_at = time.perf_counter()
        try:
            self._folder.mkdir(parents=True, exist_ok=True)
            self._app = ProcessTree(self._command, self._project)
        except (OSError, subprocess.SubprocessError) as error:
            self.gave_up = True
            self.note = f"The app cannot start: {error}"
            return
        threading.Thread(target=self._keep_output, args=(self._app.output,),
                         daemon=True).start()

    def _kill_app(self):
        if self._app is not None:
            self._app.kill()
            self._app = None
            self._app_is_gone()

    def _keep_output(self, output):
        """What the app prints goes to a file that cannot grow for ever."""
        path = self._folder / "app_output.txt"
        try:
            with open(path, "ab") as file:
                for line in output:
                    if file.tell() > OUTPUT_BYTES:
                        file.truncate(0)
                    file.write(line)
                    file.flush()
        except OSError:
            for _ in output:        # the app must never wait for us
                pass

    def status(self):
        lines = [self.note] if self.note else []
        if self.gave_up:
            lines.append("THE APP DOES NOT RUN. Plain light until you press R.")
        elif not self._playing:
            lines.append("The app is starting.")
        return lines
