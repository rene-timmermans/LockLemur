"""Lock the current session through logind and see whether it is locked."""
import os

from PySide6.QtDBus import QDBusConnection, QDBusMessage

LOGIN = "org.freedesktop.login1"
TIMEOUT = 1000


def _call(bus, service, path, interface, method, *arguments):
    message = QDBusMessage.createMethodCall(service, path, interface, method)
    message.setArguments(list(arguments))
    return bus.call(message, timeout=TIMEOUT)


def _value(reply):
    if reply.type() != QDBusMessage.MessageType.ReplyMessage or not reply.arguments():
        return None
    value = reply.arguments()[0]
    return value.variant() if hasattr(value, "variant") else value


class Session:
    def __init__(self):
        # logind escapes a leading digit in the object path.
        name = os.environ.get("XDG_SESSION_ID", "")
        escaped = "".join(c if c.isascii() and c.isalnum() and not (i == 0 and c.isdigit())
                          else f"_{ord(c):02x}" for i, c in enumerate(name))
        self.path = "/org/freedesktop/login1/session/" + (escaped or "auto")

    def locked(self):
        hint = _value(_call(QDBusConnection.systemBus(), LOGIN, self.path,
                            "org.freedesktop.DBus.Properties", "Get",
                            LOGIN + ".Session", "LockedHint"))
        if hint:
            return True
        return bool(_value(_call(QDBusConnection.sessionBus(), "org.freedesktop.ScreenSaver",
                                 "/ScreenSaver", "org.freedesktop.ScreenSaver", "GetActive")))

    def lock(self):
        """Ask for a lock. Check locked() afterwards to see whether it worked."""
        _call(QDBusConnection.systemBus(), LOGIN, self.path, LOGIN + ".Session", "Lock")
