import threading
import unittest
from unittest.mock import patch

import matplotlib

matplotlib.use("Agg")

from balancoscopio.config import Settings
from balancoscopio.state import AcquisitionState
from balancoscopio.ui import show


class UserInterfaceTests(unittest.TestCase):
    def test_draws_waveform_and_spectrum(self):
        state = AcquisitionState()
        state.samples.extend(list(range(256)) * 4)

        with (
            patch(
                "balancoscopio.ui.FuncAnimation",
                side_effect=lambda figure, update, **kwargs: update(0),
            ),
            patch("matplotlib.pyplot.show"),
        ):
            show(Settings("/dev/null", 1_000_000, 5.0, 5, 20_000), threading.Event(), state)

        import matplotlib.pyplot as plt

        plt.close("all")


if __name__ == "__main__":
    unittest.main()
