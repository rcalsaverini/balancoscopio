import unittest

from balancoscopio.trigger import find_trigger_window


class TriggerTests(unittest.TestCase):
    def test_rising_edge_aligns_threshold_crossing(self):
        result = find_trigger_window(
            bytes((0, 0, 1, 2, 3, 4, 0)),
            sample_count=5,
            threshold_code=2,
            slope="rising",
            trigger_position=0.25,
        )

        self.assertIsNotNone(result)
        self.assertEqual(result.samples, bytes((1, 2, 3, 4, 0)))
        self.assertEqual(result.samples[result.trigger_index], 2)

    def test_falling_edge_aligns_threshold_crossing(self):
        result = find_trigger_window(
            bytes((4, 3, 2, 1, 0)),
            sample_count=5,
            threshold_code=2,
            slope="falling",
            trigger_position=0.5,
        )

        self.assertIsNotNone(result)
        self.assertEqual(result.samples, bytes((4, 3, 2, 1, 0)))
        self.assertEqual(result.samples[result.trigger_index], 2)

    def test_uses_latest_crossing_with_a_complete_window(self):
        result = find_trigger_window(
            bytes((0, 3, 0, 3, 0, 3, 0, 3, 0)),
            sample_count=5,
            threshold_code=2,
            slope="rising",
            trigger_position=0.5,
        )

        self.assertIsNotNone(result)
        self.assertEqual(result.samples, bytes((3, 0, 3, 0, 3)))

    def test_returns_none_without_a_complete_trigger_window(self):
        self.assertIsNone(
            find_trigger_window(
                bytes((0, 0, 3, 3)),
                sample_count=5,
                threshold_code=2,
                slope="rising",
            )
        )
        self.assertIsNone(
            find_trigger_window(
                bytes((0, 0, 0, 0, 0)),
                sample_count=5,
                threshold_code=2,
                slope="rising",
            )
        )


if __name__ == "__main__":
    unittest.main()
