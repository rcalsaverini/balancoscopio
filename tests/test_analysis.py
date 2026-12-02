import unittest

import numpy as np

from balancoscopio.analysis import sample_rate, spectrum, to_voltage


class AnalysisTests(unittest.TestCase):
    def test_sample_rate_and_voltage_conversion(self):
        self.assertAlmostEqual(sample_rate(16), 71_428.5714, places=2)
        np.testing.assert_allclose(to_voltage(bytes((0, 128, 255)), 5.0), [0, 2.5, 5 * 255 / 256])

    def test_spectrum_finds_tone_frequency(self):
        rate = 8000
        samples = np.sin(2 * np.pi * 1000 * np.arange(1024) / rate)
        frequencies, amplitude, peak = spectrum(samples, rate)
        self.assertEqual(len(frequencies), len(amplitude))
        self.assertAlmostEqual(peak, 1000, delta=1)


if __name__ == "__main__":
    unittest.main()
