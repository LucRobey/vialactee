"""Gives the keys pressed in this window, one at a time."""
import contextlib
import sys


@contextlib.contextmanager
def keyboard():
    """Yields a function that waits for a key. It returns "" when no more can come."""
    if not sys.stdin or not sys.stdin.isatty():
        # Started by another program: it may send the keys as plain text.
        yield lambda: sys.stdin.read(1) if sys.stdin else ""
    elif sys.platform == "win32":
        import msvcrt
        with _no_freeze_on_click():
            yield msvcrt.getwch
    else:
        import termios
        import tty
        before = termios.tcgetattr(sys.stdin)
        tty.setcbreak(sys.stdin)
        try:
            yield lambda: sys.stdin.read(1)
        finally:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, before)


@contextlib.contextmanager
def _no_freeze_on_click():
    """Turns off selecting text with the mouse in a Windows console.

    A selection pauses what the window prints, and can take the next key. That
    key could be Blackout. Not reproduced on the owner's PC: a precaution.
    """
    import ctypes
    from ctypes import wintypes

    quick_edit, extended_flags = 0x0040, 0x0080
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetStdHandle.restype = wintypes.HANDLE
    console = wintypes.HANDLE(kernel.GetStdHandle(wintypes.DWORD(-10 & 0xFFFFFFFF)))
    before = wintypes.DWORD()
    known = kernel.GetConsoleMode(console, ctypes.byref(before))
    if known:
        kernel.SetConsoleMode(console, (before.value & ~quick_edit) | extended_flags)
    try:
        yield
    finally:
        if known:
            kernel.SetConsoleMode(console, before.value | extended_flags)
