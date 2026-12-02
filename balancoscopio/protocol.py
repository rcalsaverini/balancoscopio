import struct
import threading
from dataclasses import dataclass
from typing import Iterator, Protocol


MAGIC = b"\xba\x1a\xc0\x54"
HEADER = struct.Struct("<4sIHBBHHH")


@dataclass(frozen=True)
class Packet:
    sequence: int
    prescaler: int
    mode: int
    elapsed_ticks: int
    late_intervals: int
    data: bytes


class SerialReader(Protocol):
    @property
    def in_waiting(self) -> int: ...

    def read(self, size: int = 1) -> bytes: ...


def packets(
    serial_port: SerialReader, stop: threading.Event
) -> Iterator[Packet | None]:
    buffer = bytearray()
    while not stop.is_set():
        buffer.extend(serial_port.read(min(65536, serial_port.in_waiting or 1)))
        while True:
            start = buffer.find(MAGIC)
            if start < 0:
                del buffer[:-3]
                break
            del buffer[:start]
            if len(buffer) < HEADER.size:
                break

            _, sequence, count, prescaler, mode, ticks, late, checksum = HEADER.unpack_from(buffer)
            if prescaler not in (16, 32, 64, 128) or (mode, count) not in ((0, 256), (1, 1024)):
                del buffer[0]
                yield None
                continue

            end = HEADER.size + count
            if len(buffer) < end:
                break
            data = bytes(buffer[HEADER.size:end])
            calculated = (sum(data) + sum(buffer[4:16])) & 0xFFFF
            if calculated != checksum:
                del buffer[0]
                yield None
                continue

            del buffer[:end]
            yield Packet(sequence, prescaler, mode, ticks, late, data)
