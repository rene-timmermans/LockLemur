"""Decide when somebody has walked away. Pure logic: no Bluetooth, no Qt."""
from collections import deque
from dataclasses import dataclass
from statistics import mean

WAITING, NEAR, FAR, COUNTDOWN, AWAY = "waiting", "near", "far", "countdown", "away"
START_COUNTDOWN, CANCEL, LOCK, WEAK = "start_countdown", "cancel", "lock", "weak"
REARM_MARGIN = 5
# A classic link at the desk often reads 0, so never ask for more than this.
REARM_CEILING = -2
MAX_GAP = 10.0


@dataclass(frozen=True)
class Sample:
    """One measurement. rssi is None when the device has no link."""
    available: bool
    rssi: int | None = None


class Decider:
    """Arm when the device is near, then act once when it leaves.

    After a lock or a cancelled countdown nothing happens until the device has
    been near again, so an empty phone battery cannot keep locking the screen.
    """

    def __init__(self, threshold=-10, hold=5.0, countdown=5.0, window=3.0):
        self.threshold = threshold
        self.hold = hold
        self.countdown = countdown
        self.window = window
        self.reset()

    def reset(self):
        self.state = WAITING
        self.level = None
        self._recent = deque()
        self._last = None
        self._far_since = None
        self._countdown_since = None
        self._weak_reported = False

    @property
    def rearm_level(self):
        return max(self.threshold, min(self.threshold + REARM_MARGIN, REARM_CEILING))

    def remaining(self, now):
        if self.state != COUNTDOWN:
            return None
        return max(0.0, self.countdown - (now - self._countdown_since))

    def _measure(self, now, sample):
        if sample.rssi is None:
            self._recent.clear()
            self.level = None
            return
        self._recent.append((now, sample.rssi))
        while self._recent[0][0] < now - self.window:
            self._recent.popleft()
        self.level = mean(value for _time, value in self._recent)

    def _disarm(self, state):
        self.state = state
        self._far_since = self._countdown_since = None
        self._weak_reported = False

    def update(self, now, sample, idle, locked):
        """Process a sample and return an action or None.

        idle is None when the desktop cannot tell whether there was input.
        """
        counting = self.state == COUNTDOWN
        # A suspended computer or a switched off adapter says nothing about
        # where the user is.
        gap = self._last is not None and now - self._last > MAX_GAP
        if gap or not sample.available:
            self.reset()
            self._last = now
            if not sample.available:
                return CANCEL if counting else None
            self._measure(now, sample)
            return CANCEL if counting else None
        self._last = now
        self._measure(now, sample)
        if locked:
            self._disarm(AWAY)
            return CANCEL if counting else None

        if self.state in (WAITING, AWAY):
            if self.level is not None and self.level >= self.rearm_level:
                self._disarm(NEAR)
            return None

        if self.level is not None and self.level >= self.threshold:
            self._disarm(NEAR)
            return CANCEL if counting else None

        if counting:
            if idle is False:
                self._disarm(AWAY)
                return CANCEL
            if self.remaining(now) <= 0:
                self._disarm(AWAY)
                return LOCK
            return None

        self.state = FAR
        if self._far_since is None:
            self._far_since = now
        if now - self._far_since < self.hold:
            return None
        if idle is False:
            if self._weak_reported:
                return None
            self._weak_reported = True
            return WEAK
        if self.countdown <= 0:
            self._disarm(AWAY)
            return LOCK
        self.state = COUNTDOWN
        self._countdown_since = now
        return START_COUNTDOWN

    def cancel(self):
        """Stop a countdown on request."""
        if self.state == COUNTDOWN:
            self._disarm(AWAY)
