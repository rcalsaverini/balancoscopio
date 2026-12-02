import threading

from .protocol import SerialReader, packets
from .state import AcquisitionState


def receive(
    serial_port: SerialReader, stop: threading.Event, state: AcquisitionState
) -> None:
    try:
        for packet in packets(serial_port, stop):
            if packet is None:
                state.record_bad_packet()
            else:
                state.record_packet(packet)
    except Exception as error:
        state.record_error(error)
