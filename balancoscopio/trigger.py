from dataclasses import dataclass
from typing import Literal

import numpy as np


TriggerSlope = Literal["rising", "falling"]
TRIGGER_POSITION = 0.25


@dataclass(frozen=True)
class TriggerWindow:
    samples: bytes
    trigger_index: int


def find_trigger_window(
    samples: bytes,
    sample_count: int,
    threshold_code: float,
    slope: TriggerSlope,
    trigger_position: float = TRIGGER_POSITION,
) -> TriggerWindow | None:
    if slope not in ("rising", "falling"):
        raise ValueError(f"Unsupported trigger slope: {slope}")
    if not 0.0 <= trigger_position <= 1.0:
        raise ValueError("trigger_position must be between 0 and 1")
    if sample_count < 2 or len(samples) < sample_count:
        return None

    values = np.frombuffer(samples, dtype=np.uint8)
    if slope == "rising":
        crossings = np.flatnonzero(
            (values[:-1] < threshold_code) & (values[1:] >= threshold_code)
        ) + 1
    else:
        crossings = np.flatnonzero(
            (values[:-1] > threshold_code) & (values[1:] <= threshold_code)
        ) + 1

    trigger_index = round((sample_count - 1) * trigger_position)
    for crossing in reversed(crossings):
        start = int(crossing) - trigger_index
        end = start + sample_count
        if start >= 0 and end <= len(values):
            return TriggerWindow(values[start:end].tobytes(), trigger_index)
    return None
