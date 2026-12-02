import threading
import unittest

from balancoscopio.protocol import HEADER, MAGIC, Packet, packets
from balancoscopio.state import AcquisitionState


class FakeSerial:
    def __init__(self, data: bytes):
        self.data = bytearray(data)

    @property
    def in_waiting(self) -> int:
        return len(self.data)

    def read(self, size: int = 1) -> bytes:
        result = bytes(self.data[:size])
        del self.data[:size]
        return result


def encode_packet(sequence: int = 7, count: int = 256) -> bytes:
    data = bytes(range(256))
    fields = sequence.to_bytes(4, "little") + count.to_bytes(2, "little")
    fields += bytes((16, 0)) + (204).to_bytes(2, "little") + bytes(2)
    checksum = (sum(data) + sum(fields)) & 0xFFFF
    header = HEADER.pack(MAGIC, sequence, count, 16, 0, 204, 0, checksum)
    return header + data


class ProtocolTests(unittest.TestCase):
    def test_decodes_packet_and_recovers_after_bad_checksum(self):
        valid = encode_packet()
        corrupt = bytearray(valid)
        corrupt[-1] ^= 0xFF
        stream = FakeSerial(bytes(corrupt) + valid)
        decoded = packets(stream, threading.Event())

        self.assertIsNone(next(decoded))
        self.assertEqual(next(decoded), Packet(7, 16, 0, 204, 0, bytes(range(256))))

    def test_discards_noise_before_packet(self):
        decoded = packets(FakeSerial(b"noise" + encode_packet()), threading.Event())
        self.assertEqual(next(decoded), Packet(7, 16, 0, 204, 0, bytes(range(256))))

    def test_state_tracks_lost_sequences(self):
        state = AcquisitionState()
        samples = bytes((128,)) * 256
        state.record_packet(Packet(1, 16, 0, 893, 0, samples))
        state.record_packet(Packet(3, 16, 0, 893, 0, samples))

        data, stats = state.snapshot()
        self.assertEqual(data, samples)
        self.assertEqual(stats.lost, 1)
        self.assertEqual(stats.rejected, 0)


if __name__ == "__main__":
    unittest.main()
