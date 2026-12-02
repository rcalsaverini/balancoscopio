import threading

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation

from .analysis import sample_rate, spectrum, to_voltage
from .config import Settings
from .state import AcquisitionState


def show(settings: Settings, stop: threading.Event, state: AcquisitionState) -> None:
    figure, (time_axis, spectrum_axis) = plt.subplots(1, 2, figsize=(14, 5))
    figure.suptitle("Balançoscópio v0.4")
    trace, = time_axis.plot([], [])
    spectrum_line, = spectrum_axis.plot([], [])
    time_axis.set(
        xlabel="Time (ms)",
        ylabel="Voltage (V)",
        title="Time domain",
        xlim=(-settings.window_ms, 0),
        ylim=(-0.5, settings.vref + 0.5),
    )
    spectrum_axis.set(
        xlabel="Frequency (Hz)",
        ylabel="Amplitude (V peak)",
        title="Frequency domain",
        ylim=(0, settings.vref),
    )
    time_axis.grid(alpha=0.3)
    spectrum_axis.grid(alpha=0.3)
    info = spectrum_axis.text(
        0.98, 0.98, "", transform=spectrum_axis.transAxes, va="top", ha="right",
        family="monospace", fontsize=9,
    )
    figure.tight_layout()

    def update(_):
        sample_data, stats = state.snapshot()
        voltage = to_voltage(sample_data, settings.vref)
        rate = sample_rate(stats.prescaler)
        spectrum_axis.set_xlim(0, min(settings.max_freq, rate / 2))
        peak = float("nan")

        if len(voltage) >= 256:
            window_size = min(len(voltage), int(settings.window_ms * rate / 1000) + 1)
            trace.set_data(
                (np.arange(window_size) - window_size + 1) * 1000 / rate,
                voltage[-window_size:],
            )
            window = voltage[-8192:]
            frequencies, amplitude, peak = spectrum(window, rate)
            spectrum_line.set_data(frequencies, amplitude)
        else:
            trace.set_data([], [])
            spectrum_line.set_data([], [])

        info.set_text(
            f"Mode: {'burst' if stats.mode else 'continuous'} /{stats.prescaler}\n"
            f"ADC:   {rate / 1000:8.2f} kS/s\n"
            f"Local: {stats.local / 1000:8.2f} kS/s\n"
            f"RX:    {stats.rx / 1000:8.2f} kS/s\n"
            f"Peak:  {peak:8.2f} Hz\n"
            f"N:     {min(len(voltage), 8192):8d}\n"
            f"Lost:  {stats.lost:8d}\nBad:   {stats.bad:8d}\n"
            f"Late:  {stats.late:8d}\nReject:{stats.rejected:8d}\n{stats.error}"
        )
        return trace, spectrum_line, info

    animation = FuncAnimation(
        figure, update, interval=50, blit=False, cache_frame_data=False
    )
    try:
        plt.show()
    finally:
        stop.set()
        del animation
