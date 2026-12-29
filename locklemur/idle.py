"""Watch for keyboard and mouse input with the Wayland ext-idle-notify protocol.

Speaks the wire protocol directly, so no Wayland bindings are needed. Version 2
of the protocol ignores idle inhibitors, so a playing video is not seen as input.
"""
import os
import socket
import struct
import threading

DISPLAY, REGISTRY, SYNC, SEAT, NOTIFIER, NOTIFICATION = 1, 2, 3, 4, 5, 6


def _string(text):
    data = text.encode() + b"\0"
    return struct.pack("<I", len(data)) + data + bytes(-len(data) % 4)


def display_path():
    name = os.environ.get("WAYLAND_DISPLAY")
    if not name:
        return None
    return os.path.join(os.environ.get("XDG_RUNTIME_DIR", ""), name)


class IdleWatcher(threading.Thread):
    """idle is True or False, or None when the desktop does not support this."""

    def __init__(self, seconds, path=None):
        super().__init__(daemon=True)
        self.milliseconds = max(1, int(seconds * 1000))
        self.path = path or display_path()
        self.idle = None
        self.sock = None
        self.stopped = False

    def stop(self):
        self.stopped = True
        if self.sock is not None:
            try:
                self.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def _request(self, target, opcode, body=b""):
        self.sock.sendall(struct.pack("<IHH", target, opcode, 8 + len(body)) + body)

    def _bind(self, name, interface, version, new_id):
        self._request(REGISTRY, 0, struct.pack("<I", name) + _string(interface)
                      + struct.pack("<II", version, new_id))

    def run(self):
        if not self.path:
            return
        try:
            with socket.socket(socket.AF_UNIX) as self.sock:
                self.sock.connect(self.path)
                if not self.stopped:
                    self._listen()
        except OSError:
            pass
        finally:
            self.idle = None

    def _listen(self):
        self._request(DISPLAY, 1, struct.pack("<I", REGISTRY))
        self._request(DISPLAY, 0, struct.pack("<I", SYNC))
        found, buffer = {}, b""
        while data := self.sock.recv(65536):
            buffer += data
            while len(buffer) >= 8:
                target, opcode, size = struct.unpack_from("<IHH", buffer)
                if size < 8:
                    return
                if len(buffer) < size:
                    break
                body, buffer = buffer[8:size], buffer[size:]
                if target == DISPLAY and opcode == 0:
                    return
                if target == REGISTRY and opcode == 0:
                    name, length = struct.unpack_from("<II", body)
                    interface = body[8:8 + length - 1].decode()
                    found.setdefault(interface, (name, struct.unpack("<I", body[-4:])[0]))
                elif target == SYNC and opcode == 0:
                    if not self._subscribe(found):
                        return
                elif target == NOTIFICATION:
                    self.idle = opcode == 0

    def _subscribe(self, found):
        seat, notifier = found.get("wl_seat"), found.get("ext_idle_notifier_v1")
        if seat is None or notifier is None:
            return False
        version = min(notifier[1], 2)
        self._bind(seat[0], "wl_seat", 1, SEAT)
        self._bind(notifier[0], "ext_idle_notifier_v1", version, NOTIFIER)
        self._request(NOTIFIER, version, struct.pack("<III", NOTIFICATION, self.milliseconds, SEAT))
        self.idle = False
        return True
