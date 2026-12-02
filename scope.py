import threading

import serial

from balancoscopio.acquisition import receive
from balancoscopio.config import parse_args
from balancoscopio.state import AcquisitionState
from balancoscopio.ui import show


def main() -> None:
    settings = parse_args()
    serial_port = serial.Serial(settings.port, settings.baud, timeout=0.05)
    stop = threading.Event()
    state = AcquisitionState()
    thread = threading.Thread(
        target=receive, args=(serial_port, stop, state), daemon=True
    )
    thread.start()
    try:
        show(settings, stop, state)
    finally:
        stop.set()
        thread.join(timeout=1)
        serial_port.close()


if __name__ == "__main__":
    main()
