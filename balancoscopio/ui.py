import threading

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import RadioButtons, Slider

from .analysis import sample_rate, spectrum, to_voltage
from .config import Settings
from .state import AcquisitionState
from .trigger import TRIGGER_POSITION, TriggerSlope, find_trigger_window


def show(settings: Settings, stop: threading.Event, state: AcquisitionState) -> None:
    figure, (time_axis, spectrum_axis) = plt.subplots(1, 2, figsize=(14, 6))
    figure.suptitle("Balançoscópio v0.5")
    figure.subplots_adjust(bottom=0.30, top=0.90, wspace=0.25)
    trace, = time_axis.plot([], [])
    spectrum_line, = spectrum_axis.plot([], [])
    time_axis.axvline(0, color="tab:red", linestyle="--", alpha=0.6)
    trigger_level_line = time_axis.axhline(
        settings.vref / 2, color="tab:green", linestyle=":", alpha=0.6
    )
    time_axis.set(
        xlabel="Time (ms)",
        ylabel="Voltage (V)",
        title="Time domain",
        xlim=(-settings.window_ms * 0.25, settings.window_ms * 0.75),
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
    time_min = max(0.05, min(0.1, settings.window_ms))
    time_max = max(14.0, settings.window_ms, time_min * 2)
    time_window = Slider(
        figure.add_axes([0.12, 0.19, 0.34, 0.035]),
        "Time window (ms)",
        time_min,
        time_max,
        valinit=settings.window_ms,
        valstep=0.1,
    )
    voltage_min = max(settings.vref / 20, 0.05)
    voltage_max = max(settings.vref * 2, settings.vref + 1, voltage_min * 2)
    voltage_range = Slider(
        figure.add_axes([0.12, 0.10, 0.34, 0.035]),
        "Voltage range (V)",
        voltage_min,
        voltage_max,
        valinit=settings.vref + 1,
        valstep=max(settings.vref / 100, 0.01),
    )
    trigger_level = Slider(
        figure.add_axes([0.60, 0.19, 0.32, 0.035]),
        "Trigger level (V)",
        0,
        settings.vref,
        valinit=settings.vref / 2,
        valstep=settings.vref / 256,
    )
    trigger_slope = RadioButtons(
        figure.add_axes([0.61, 0.055, 0.20, 0.14]),
        ("Rising", "Falling"),
        active=0,
    )
    last_triggered = False

    def update(_):
        nonlocal last_triggered
        sample_data, stats = state.snapshot()
        voltage = to_voltage(sample_data, settings.vref)
        rate = sample_rate(stats.prescaler)
        spectrum_axis.set_xlim(0, min(settings.max_freq, rate / 2))
        peak = float("nan")

        window_samples = max(2, int(time_window.val * rate / 1000) + 1)
        trigger_index = round((window_samples - 1) * TRIGGER_POSITION)
        pretrigger_ms = trigger_index * 1000 / rate
        posttrigger_ms = (window_samples - 1 - trigger_index) * 1000 / rate
        time_axis.set_xlim(-pretrigger_ms, posttrigger_ms)

        slope: TriggerSlope = (
            "rising" if trigger_slope.value_selected == "Rising" else "falling"
        )
        trigger = find_trigger_window(
            sample_data,
            window_samples,
            trigger_level.val * 256 / settings.vref,
            slope,
            TRIGGER_POSITION,
        )
        if trigger is not None:
            triggered_voltage = to_voltage(trigger.samples, settings.vref)
            time_axis_trace = (
                np.arange(window_samples) - trigger.trigger_index
            ) * 1000 / rate
            trace.set_data(time_axis_trace, triggered_voltage)
            last_triggered = True

        voltage_center = settings.vref / 2
        half_range = voltage_range.val / 2
        time_axis.set_ylim(voltage_center - half_range, voltage_center + half_range)
        trigger_level_line.set_ydata([trigger_level.val, trigger_level.val])

        if len(voltage) >= 256:
            window = voltage[-8192:]
            frequencies, amplitude, peak = spectrum(window, rate)
            spectrum_line.set_data(frequencies, amplitude)
        else:
            spectrum_line.set_data([], [])

        trigger_status = (
            "locked" if trigger is not None
            else "hold" if last_triggered
            else "armed"
        )
        info.set_text(
            f"Mode: {'burst' if stats.mode else 'continuous'} /{stats.prescaler}\n"
            f"ADC:   {rate / 1000:8.2f} kS/s\n"
            f"Local: {stats.local / 1000:8.2f} kS/s\n"
            f"RX:    {stats.rx / 1000:8.2f} kS/s\n"
            f"Peak:  {peak:8.2f} Hz\n"
            f"N:     {min(len(voltage), 8192):8d}\n"
            f"Trigger:{trigger_status}\n"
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
