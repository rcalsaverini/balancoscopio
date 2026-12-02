import numpy as np


def sample_rate(prescaler: int) -> float:
    return 16_000_000 / (14 * prescaler)


def to_voltage(samples: bytes, vref: float) -> np.ndarray:
    return np.frombuffer(samples, dtype=np.uint8).astype(float) * vref / 256


def spectrum(samples: np.ndarray, rate: float) -> tuple[np.ndarray, np.ndarray, float]:
    window = np.hanning(len(samples))
    amplitude = 2 * np.abs(np.fft.rfft((samples - samples.mean()) * window)) / window.sum()
    amplitude[0] /= 2
    if len(samples) % 2 == 0:
        amplitude[-1] /= 2

    frequencies = np.fft.rfftfreq(len(samples), 1 / rate)
    index = int(np.argmax(amplitude[1:])) + 1
    peak = float("nan")
    if amplitude[index] > 1e-9:
        peak = frequencies[index]
        if 0 < index < len(amplitude) - 1:
            a, b, c = np.log(np.maximum(amplitude[index - 1:index + 2], 1e-15))
            denominator = a - 2 * b + c
            if abs(denominator) > 1e-12:
                peak += np.clip(0.5 * (a - c) / denominator, -0.5, 0.5) * rate / len(samples)
    return frequencies, amplitude, float(peak)
