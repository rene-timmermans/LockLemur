import csv
from pathlib import Path
import unittest

from locklemur.decision import (AWAY, CANCEL, COUNTDOWN, LOCK, NEAR, START_COUNTDOWN, WAITING, WEAK,
                                Decider, Sample)


def run(decider, start, seconds, rssi, idle=True, locked=False, available=True):
    """Feed two samples per second and return [(time, action)]."""
    actions = []
    for i in range(int(seconds * 2)):
        now = start + i / 2
        action = decider.update(now, Sample(available, rssi), idle, locked)
        if action:
            actions.append((now, action))
    return actions


class DecisionTest(unittest.TestCase):
    def names(self, actions):
        return [name for _time, name in actions]

    def test_locks_once_after_leaving(self):
        d = Decider()
        self.assertEqual(run(d, 0, 20, 2), [])
        actions = run(d, 20, 120, -28)
        self.assertEqual(self.names(actions), [START_COUNTDOWN, LOCK])
        self.assertEqual(actions[1][0] - actions[0][0], 5)
        self.assertEqual(d.state, AWAY)

    def test_lost_link_locks(self):
        d = Decider()
        run(d, 0, 10, 2)
        self.assertEqual(self.names(run(d, 10, 60, None)), [START_COUNTDOWN, LOCK])

    def test_locks_again_after_return(self):
        d = Decider()
        run(d, 0, 10, 2)
        run(d, 10, 30, -28)
        self.assertEqual(run(d, 40, 10, 2), [])
        self.assertEqual(self.names(run(d, 50, 30, -28)), [START_COUNTDOWN, LOCK])

    def test_high_threshold_rearms_at_desk_level(self):
        d = Decider(threshold=-3)
        run(d, 0, 10, 0)
        self.assertEqual(self.names(run(d, 10, 30, -28)), [START_COUNTDOWN, LOCK])
        run(d, 40, 10, 0)
        self.assertEqual(d.state, NEAR)
        self.assertEqual([Decider(t).rearm_level for t in (-80, -10, -3, 4)], [-75, -5, -2, 4])

    def test_without_countdown_locks_at_once_but_not_during_input(self):
        d = Decider(hold=1, countdown=0)
        run(d, 0, 10, 2)
        self.assertEqual(self.names(run(d, 10, 30, -28, idle=False)), [WEAK])
        self.assertEqual(run(d, 40, 60, -28), [(40, LOCK)])

    def test_never_arms_without_device(self):
        self.assertEqual(run(Decider(), 0, 600, None), [])

    def test_input_prevents_countdown_and_reports_once(self):
        d = Decider()
        run(d, 0, 10, 2)
        self.assertEqual(self.names(run(d, 10, 60, -28, idle=False)), [WEAK])
        self.assertEqual(self.names(run(d, 70, 30, -28)), [START_COUNTDOWN, LOCK])

    def test_input_cancels_countdown_until_near_again(self):
        d = Decider()
        run(d, 0, 10, 2)
        run(d, 10, 10, -28)
        self.assertEqual(d.state, COUNTDOWN)
        self.assertEqual(self.names(run(d, 20, 1, -28, idle=False)), [CANCEL])
        self.assertEqual(run(d, 21, 120, -28), [])

    def test_return_cancels_countdown(self):
        d = Decider()
        run(d, 0, 10, 2)
        run(d, 10, 9, -12)
        self.assertEqual(d.state, COUNTDOWN)
        self.assertEqual(self.names(run(d, 19, 3, 8)), [CANCEL])
        self.assertEqual(d.state, NEAR)

    def test_short_dip_is_ignored(self):
        d = Decider()
        run(d, 0, 10, 2)
        self.assertEqual(run(d, 10, 3, -28), [])
        self.assertEqual(run(d, 13, 60, 2), [])

    def test_adapter_off_never_locks(self):
        d = Decider()
        run(d, 0, 10, 2)
        self.assertEqual(run(d, 10, 60, None, available=False), [])
        self.assertEqual(run(d, 70, 60, None), [])

    def test_adapter_off_stops_countdown(self):
        d = Decider()
        run(d, 0, 10, 2)
        run(d, 10, 10, -28)
        self.assertEqual(self.names(run(d, 20, 5, None, available=False)), [CANCEL])

    def test_suspend_disarms(self):
        d = Decider()
        run(d, 0, 10, 2)
        self.assertEqual(run(d, 3600, 60, None), [])
        self.assertEqual(d.state, WAITING)

    def test_manual_lock_disarms(self):
        d = Decider()
        run(d, 0, 10, 2)
        self.assertEqual(run(d, 10, 60, -28, locked=True), [])
        self.assertEqual(run(d, 70, 60, -28), [])

    def test_unknown_input_still_locks(self):
        d = Decider()
        run(d, 0, 10, 2)
        self.assertEqual(self.names(run(d, 10, 60, -28, idle=None)), [START_COUNTDOWN, LOCK])

    def test_recorded_walks(self):
        path = Path(__file__).parent / "data" / "two-walks.csv"
        d, locks = Decider(), []
        with path.open(newline="") as handle:
            for row in csv.DictReader(handle):
                rssi = int(row["rssi"]) if row["rssi"] else None
                if d.update(float(row["seconds"]), Sample(True, rssi), True, False) == LOCK:
                    locks.append((row["phase"], float(row["seconds"])))
        self.assertEqual([phase for phase, _time in locks], ["away", "away"])


if __name__ == "__main__":
    unittest.main()
