import threading
import unittest
from unittest.mock import patch

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.widgets import RadioButtons as MatplotlibRadioButtons
from matplotlib.widgets import Slider as MatplotlibSlider

from balancoscopio.config import Settings
from balancoscopio.state import AcquisitionState
from balancoscopio.ui import show


class UserInterfaceTests(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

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

    def test_holds_last_triggered_trace_when_edge_disappears(self):
        state = AcquisitionState()
        state.samples.extend(list(range(256)) * 4)

        def animate(figure, update, **kwargs):
            self.assertEqual(len(figure.axes), 6)
            trace, _, _ = update(0)
            triggered_trace = trace.get_ydata().copy()
            with state.lock:
                state.samples.clear()
                state.samples.extend([255] * 1024)
            trace, _, info = update(1)
            np.testing.assert_array_equal(trace.get_ydata(), triggered_trace)
            self.assertIn("Trigger:hold", info.get_text())
            with state.lock:
                state.samples.clear()
            trace, _, _ = update(2)
            np.testing.assert_array_equal(trace.get_ydata(), triggered_trace)

        with (
            patch("balancoscopio.ui.FuncAnimation", side_effect=animate),
            patch("matplotlib.pyplot.show"),
        ):
            show(Settings("/dev/null", 1_000_000, 5.0, 5, 20_000), threading.Event(), state)

    def test_scale_and_trigger_controls_update_display(self):
        state = AcquisitionState()
        triangle = list(range(101)) + list(range(99, -1, -1))
        state.samples.extend((triangle * 5) + triangle[:19])
        sliders = []
        slope_controls = []

        def create_slider(*args, **kwargs):
            slider = MatplotlibSlider(*args, **kwargs)
            sliders.append(slider)
            return slider

        def create_slope_controls(*args, **kwargs):
            controls = MatplotlibRadioButtons(*args, **kwargs)
            slope_controls.append(controls)
            return controls

        def animate(figure, update, **kwargs):
            sliders[0].set_val(10.0)
            sliders[1].set_val(2.0)
            sliders[2].set_val(1.0)
            slope_controls[0].set_active(1)
            trace, _, _ = update(0)

            self.assertAlmostEqual(
                figure.axes[0].get_xlim()[1] - figure.axes[0].get_xlim()[0],
                10.0,
                delta=0.1,
            )
            np.testing.assert_allclose(figure.axes[0].get_ylim(), (1.5, 3.5))
            trigger_index = trace.get_xdata().tolist().index(0)
            trigger_code = sliders[2].val * 256 / 5
            current_code = trace.get_ydata()[trigger_index] * 256 / 5
            previous_code = trace.get_ydata()[trigger_index - 1] * 256 / 5
            self.assertGreater(previous_code, trigger_code)
            self.assertLessEqual(current_code, trigger_code)

        with (
            patch("balancoscopio.ui.Slider", side_effect=create_slider),
            patch("balancoscopio.ui.RadioButtons", side_effect=create_slope_controls),
            patch("balancoscopio.ui.FuncAnimation", side_effect=animate),
            patch("matplotlib.pyplot.show"),
        ):
            show(Settings("/dev/null", 1_000_000, 5.0, 5, 20_000), threading.Event(), state)


if __name__ == "__main__":
    unittest.main()
