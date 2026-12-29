from unittest import TestCase
from src.traffic.signal_state import update_counts


class SignalTests(TestCase):
    def test_stop_classes_share_counter(self):
        state = update_counts((0, 3, 0), "yellow")
        self.assertEqual(update_counts(state, "red"), (2, 0, 0))

    def test_direction_change(self):
        state = update_counts((3, 0, 0), "all_green")
        self.assertEqual(state, (0, 1, 0))
        self.assertEqual(update_counts(state, "left"), (0, 0, 1))

    def test_unrelated_label(self):
        self.assertEqual(update_counts((0, 0, 2), "cone"), (0, 0, 2))
