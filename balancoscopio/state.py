import threading
import time
from collections import deque
from dataclasses import dataclass

from .protocol import Packet


@dataclass
class AcquisitionStats:
    prescaler: int = 32
    mode: int = 0
    rx: float = 0.0
    local: float = 0.0
    lost: int = 0
    bad: int = 0
    late: int = 0
    rejected: int = 0
    error: str = ""


class AcquisitionState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.samples: deque[int] = deque(maxlen=16384)
        self.stats = AcquisitionStats()
        self._previous_sequence: int | None = None
        self._configuration: tuple[int, int] | None = None
        self._count: int = 0
        self._started = time.monotonic()

    def record_bad_packet(self) -> None:
        with self.lock:
            self.stats.bad += 1
            self.samples.clear()

    def record_packet(self, packet: Packet) -> None:
        with self.lock:
            count = len(packet.data)
            rate = 16_000_000 / (14 * packet.prescaler)
            expected_ticks = (count - 1) / rate / 4e-6
            valid = packet.late_intervals == 0 and abs(packet.elapsed_ticks - expected_ticks) <= 2
            configuration = (packet.prescaler, packet.mode)
            delta = (
                (packet.sequence - self._previous_sequence) & 0xFFFFFFFF
                if self._previous_sequence is not None
                else 1
            )
            if delta != 1 or self._configuration != configuration or packet.mode:
                self.samples.clear()
            if 1 < delta < 0x80000000 and self._configuration == configuration:
                self.stats.lost += delta - 1

            self._previous_sequence = packet.sequence
            self._configuration = configuration
            self.stats.prescaler = packet.prescaler
            self.stats.mode = packet.mode
            self.stats.local = (
                (count - 1) / (packet.elapsed_ticks * 4e-6)
                if packet.elapsed_ticks
                else 0.0
            )
            self.stats.late += packet.late_intervals
            if valid:
                self.samples.extend(packet.data)
            else:
                self.stats.rejected += 1
                self.samples.clear()

            self._count += count
            now = time.monotonic()
            if now - self._started >= 1:
                self.stats.rx = self._count / (now - self._started)
                self._count = 0
                self._started = now

    def record_error(self, error: Exception) -> None:
        with self.lock:
            self.stats.error = str(error)
            self.samples.clear()

    def snapshot(self) -> tuple[bytes, AcquisitionStats]:
        with self.lock:
            return bytes(self.samples), AcquisitionStats(**vars(self.stats))
