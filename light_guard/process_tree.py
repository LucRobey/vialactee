"""Starts a program so that it can be stopped with everything it started.

The app opens other programs (its panel, the web page). They must not stay when the app
is killed: they would keep the ports that the next app needs.
"""
import os
import signal
import subprocess
import sys


class ProcessTree:
    """Everything also stops when Light Guard itself dies. Linux needs the help of the
    program for that: see stop_with_light_guard()."""

    def __init__(self, command, folder):
        kind = _windows_kind() if sys.platform == "win32" else {"start_new_session": True}
        self._program = subprocess.Popen(command, cwd=folder, stdin=subprocess.DEVNULL,
                                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                         **kind)
        self.output = self._program.stdout
        self._job = _put_in_job(self._program) if sys.platform == "win32" else None

    def exit_code(self):
        """None while the program runs."""
        return self._program.poll()

    def kill(self):
        """Also when the program has ended already: what it started may still run."""
        if self._job:
            _end_job(self._job)
            self._job = None
        elif sys.platform != "win32":
            try:
                os.killpg(self._program.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        self._program.kill()
        self._program.wait()


def stop_with_light_guard():
    """The app calls this at its start. On Windows, its job does it already."""
    if sys.platform.startswith("linux"):
        import ctypes
        parent_death_signal = 1
        ctypes.CDLL(None).prctl(parent_death_signal, signal.SIGKILL)


# ---- Windows: a "job" holds a program and all that it starts -------------------------

def _windows_kind():
    # It waits until it is in the job, so that nothing it starts can escape.
    suspended = 0x00000004
    return {"creationflags": subprocess.CREATE_NO_WINDOW | suspended}


def _windows():
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)
    kernel.SetInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int,
                                               ctypes.c_void_p, wintypes.DWORD)
    kernel.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
    kernel.TerminateJobObject.argtypes = (wintypes.HANDLE, wintypes.UINT)
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    return ctypes, wintypes, kernel


def _put_in_job(program):
    ctypes, wintypes, kernel = _windows()

    class Basic(ctypes.Structure):
        _fields_ = [("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64),
                    ("flags", wintypes.DWORD), ("min_set", ctypes.c_size_t),
                    ("max_set", ctypes.c_size_t), ("processes", wintypes.DWORD),
                    ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD),
                    ("scheduling", wintypes.DWORD)]

    class Extended(ctypes.Structure):
        _fields_ = [("basic", Basic), ("io", ctypes.c_uint64 * 6),
                    ("memory", ctypes.c_size_t * 4)]

    kill_on_close, extended_limits = 0x2000, 9
    limits = Extended()
    limits.basic.flags = kill_on_close
    handle = wintypes.HANDLE(int(program._handle))
    job = kernel.CreateJobObjectW(None, None)
    try:
        if not (job and kernel.SetInformationJobObject(
                    job, extended_limits, ctypes.byref(limits), ctypes.sizeof(limits))
                and kernel.AssignProcessToJobObject(job, handle)):
            raise ctypes.WinError(ctypes.get_last_error())
        resume = ctypes.WinDLL("ntdll").NtResumeProcess
        resume.argtypes = (wintypes.HANDLE,)
        resume(handle)
    except OSError:
        program.kill()
        raise
    return job


def _end_job(job):
    _, _, kernel = _windows()
    kernel.TerminateJobObject(job, 1)
    kernel.CloseHandle(job)
