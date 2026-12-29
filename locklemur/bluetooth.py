"""Measure the link to a paired device through the kernel, without root."""
import array
import fcntl
import re
import select
import socket
import struct
import subprocess
import threading
import time

from .decision import Sample

HCIGETDEVINFO = 0x800448D3
HCIGETCONNLIST = 0x800448D4
SOL_HCI, HCI_FILTER = 0, 2
HCI_COMMAND_PKT, HCI_EVENT_PKT = 0x01, 0x04
EVT_CMD_COMPLETE = 0x0E
OP_READ_RSSI = 0x1405
CLASSIC, LE = 0x01, 0x80
SDP_PSM = 1
MAX_ADAPTERS = 8
MAX_CONNS = 32


class Hci:
    """Raw HCI socket on the first adapter that is switched on."""

    def __init__(self):
        self.sock = None
        self.dev_id = None

    def close(self):
        if self.sock is not None:
            self.sock.close()
        self.sock = None

    def _is_up(self, sock, dev_id):
        info = array.array("B", struct.pack("<H", dev_id) + bytes(254))
        try:
            fcntl.ioctl(sock, HCIGETDEVINFO, info, True)
        except OSError:
            return False
        return bool(struct.unpack_from("<I", info.tobytes(), 16)[0] & 1)

    def ready(self):
        if self.sock is not None and self._is_up(self.sock, self.dev_id):
            return True
        self.close()
        sock = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_RAW, socket.BTPROTO_HCI)
        try:
            for dev_id in range(MAX_ADAPTERS):
                if self._is_up(sock, dev_id):
                    sock.setsockopt(SOL_HCI, HCI_FILTER, struct.pack(
                        "<IIIH2x", 1 << HCI_EVENT_PKT, 1 << EVT_CMD_COMPLETE, 0, OP_READ_RSSI))
                    sock.bind((dev_id,))
                    self.sock, self.dev_id = sock, dev_id
                    return True
        finally:
            if self.sock is None:
                sock.close()
        return False

    def connections(self):
        buf = array.array("B", struct.pack("<HH", self.dev_id, MAX_CONNS)
                          + bytes(16 * MAX_CONNS))
        fcntl.ioctl(self.sock, HCIGETCONNLIST, buf, True)
        raw = buf.tobytes()
        result = {}
        for i in range(struct.unpack_from("<H", raw, 2)[0]):
            handle, addr, kind, _out, _state, _mode = struct.unpack_from("<H6sBBHI", raw, 4 + 16 * i)
            if kind in (CLASSIC, LE):
                result[":".join(f"{b:02X}" for b in reversed(addr))] = handle
        return result

    def rssi(self, handle, timeout=1.0):
        self.sock.send(struct.pack("<BHBH", HCI_COMMAND_PKT, OP_READ_RSSI, 2, handle))
        deadline = time.monotonic() + timeout
        while (left := deadline - time.monotonic()) > 0:
            if not select.select([self.sock], [], [], left)[0]:
                break
            packet = self.sock.recv(260)
            if len(packet) < 10:
                continue
            _t, _e, _l, _n, opcode, status, got, value = struct.unpack_from("<BBBBHBHb", packet)
            if opcode == OP_READ_RSSI and got & 0x0FFF == handle:
                return value if status == 0 else None
        return None

    def sample(self, address):
        try:
            if not self.ready():
                return Sample(False)
            handle = self.connections().get(address)
            return Sample(True, None if handle is None else self.rssi(handle))
        except OSError:
            self.close()
            return Sample(False)


class LinkKeeper(threading.Thread):
    """Hold a classic link open through SDP, so no audio profile is started."""

    def __init__(self, address):
        super().__init__(daemon=True)
        self.address = address
        self.stopped = threading.Event()

    def run(self):
        while not self.stopped.is_set():
            try:
                with socket.socket(socket.AF_BLUETOOTH, socket.SOCK_SEQPACKET,
                                   socket.BTPROTO_L2CAP) as sock:
                    sock.settimeout(10)
                    sock.connect((self.address, SDP_PSM))
                    sock.settimeout(1)
                    while not self.stopped.is_set():
                        try:
                            if not sock.recv(1024):
                                break
                        except TimeoutError:
                            pass
            except OSError:
                pass
            # Leave air time for headsets and mice between attempts.
            self.stopped.wait(5)


class Monitor(threading.Thread):
    """Call on_sample(time, sample) twice per second."""

    def __init__(self, address, on_sample, interval=0.5):
        super().__init__(daemon=True)
        self.address = address
        self.on_sample = on_sample
        self.interval = interval
        self.stopped = threading.Event()
        self.keeper = LinkKeeper(address)

    def stop(self):
        self.stopped.set()
        self.keeper.stopped.set()

    def run(self):
        hci = Hci()
        self.keeper.start()
        while not self.stopped.is_set():
            sample = hci.sample(self.address)
            if not self.stopped.is_set():
                # Unlike monotonic, this clock includes time spent in suspend.
                self.on_sample(time.clock_gettime(time.CLOCK_BOOTTIME), sample)
            self.stopped.wait(self.interval)
        hci.close()


def _bluetoothctl(*arguments):
    try:
        return subprocess.run(["bluetoothctl", *arguments], capture_output=True, text=True,
                              timeout=5, stdin=subprocess.DEVNULL).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def paired_devices():
    """Return [(address, name)], phones first and without mice and keyboards."""
    result = []
    for address, name in re.findall(r"^Device (\S+) (.*)$", _bluetoothctl("devices", "Paired"), re.M):
        match = re.search(r"^\s*Icon: (\S+)", _bluetoothctl("info", address), re.M)
        icon = match[1] if match else ""
        if not icon.startswith("input-"):
            result.append((icon != "phone", name, address))
    return [(address, name) for _order, name, address in sorted(result)]
