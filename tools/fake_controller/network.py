"""Receives messages and tells whether each one was broadcast.

Python cannot say this on Windows, so there we call Windows directly.
"""
import select
import socket
import struct
import sys

BIGGEST_MESSAGE = 2048


def open_socket(ip, port):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
    if sys.platform != "win32":
        # Lets a sender on this computer use the same port on another address.
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((ip, port))
    return sock


class Receiver:
    def __init__(self, sock):
        self._sock = sock
        self._read = self._read_plain
        self.can_see_broadcast = False
        if sys.platform == "win32":
            try:
                self._read = _windows_reader(sock)
                self.can_see_broadcast = True
            except OSError:
                pass
        elif hasattr(socket, "IP_PKTINFO"):
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_PKTINFO, 1)
            self._read = self._read_with_destination
            self.can_see_broadcast = True

    def next(self, wait_s):
        """(data, (ip, port), broadcast) or None if nothing came in time."""
        if not select.select([self._sock], [], [], wait_s)[0]:
            return None
        try:
            return self._read()
        except ConnectionResetError:
            # Windows reports here that an earlier reply found nobody.
            return None

    def _read_plain(self):
        data, sender = self._sock.recvfrom(BIGGEST_MESSAGE)
        return data, sender, None

    def _read_with_destination(self):
        data, extra, _, sender = self._sock.recvmsg(
            BIGGEST_MESSAGE, socket.CMSG_SPACE(12))
        broadcast = None
        for level, kind, value in extra:
            if level == socket.IPPROTO_IP and kind == socket.IP_PKTINFO:
                _, own_address, destination = struct.unpack("i4s4s", value[:12])
                broadcast = destination != own_address
        return data, sender, broadcast


def _windows_reader(sock):
    import ctypes
    from ctypes import wintypes

    class Buffer(ctypes.Structure):
        _fields_ = [("len", wintypes.ULONG), ("buf", ctypes.c_void_p)]

    class Message(ctypes.Structure):
        _fields_ = [("name", ctypes.c_void_p), ("namelen", ctypes.c_int),
                    ("buffers", ctypes.POINTER(Buffer)),
                    ("buffer_count", wintypes.DWORD),
                    ("control", Buffer), ("flags", wintypes.DWORD)]

    get_extension = 0xC8000006      # SIO_GET_EXTENSION_FUNCTION_POINTER
    broadcast_or_multicast = 0x0400 | 0x0800    # MSG_BCAST, MSG_MCAST
    message_too_long = 10040

    winsock = ctypes.WinDLL("ws2_32", use_last_error=True)
    handle = ctypes.c_size_t(sock.fileno())
    wsa_recv_msg_id = (ctypes.c_ubyte * 16).from_buffer_copy(
        struct.pack("<IHH", 0xF689D7C8, 0x6F1F, 0x436B)
        + bytes.fromhex("8A53E54FE351C322"))
    pointer = ctypes.c_void_p()
    size = wintypes.DWORD()
    if winsock.WSAIoctl(handle, wintypes.DWORD(get_extension),
                        ctypes.byref(wsa_recv_msg_id), 16,
                        ctypes.byref(pointer), ctypes.sizeof(pointer),
                        ctypes.byref(size), None, None):
        raise ctypes.WinError(ctypes.get_last_error())
    wsa_recv_msg = ctypes.WINFUNCTYPE(
        ctypes.c_int, ctypes.c_size_t, ctypes.POINTER(Message),
        ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p, ctypes.c_void_p,
        use_last_error=True)(pointer.value)

    data = ctypes.create_string_buffer(BIGGEST_MESSAGE)
    sender = ctypes.create_string_buffer(16)
    buffer = Buffer(BIGGEST_MESSAGE, ctypes.addressof(data))

    def read():
        message = Message(ctypes.addressof(sender), 16, ctypes.pointer(buffer),
                          1, Buffer(0, None), 0)
        received = wintypes.DWORD()
        if wsa_recv_msg(handle.value, ctypes.byref(message),
                        ctypes.byref(received), None, None):
            error = ctypes.get_last_error()
            if error != message_too_long:
                raise ctypes.WinError(error)
        port = int.from_bytes(sender.raw[2:4], "big")
        ip = socket.inet_ntoa(sender.raw[4:8])
        return (data.raw[:received.value], (ip, port),
                bool(message.flags & broadcast_or_multicast))

    return read
