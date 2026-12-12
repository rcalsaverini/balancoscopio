# Balançoscópio

**Maturity: Experimental.** A learning-oriented hardware and software prototype; not calibrated laboratory instrumentation.

Balançoscópio is a compact oscilloscope and spectrum analyzer built from an
Arduino Nano/ATmega328P and a Python host application.

The firmware samples analog input A0 and sends binary packets over UART. The
Python application decodes those packets, displays the time-domain waveform,
calculates a Fast Fourier Transform spectrum, and reports acquisition statistics.

## Features

- 8-bit ADC samples from Arduino pin A0
- Burst or continuous acquisition modes
- 1 MHz UART transport
- Time-domain voltage plot
- Software edge trigger with adjustable time and voltage ranges
- Frequency-domain FFT plot with interpolated peak frequency
- Packet sequence, timing, jitter, and checksum diagnostics
- Configurable reference voltage, window size, frequency limit, port, and baud rate

## Repository layout

- `firmware/firmware.ino` - firmware setup and acquisition-mode orchestration
- `firmware/config.h` - compile-time experiment settings and derived values
- `firmware/acquisition_logic.h` - sample interval accounting
- `firmware/protocol.h/.cpp` - binary packet header serialization
- `firmware/peripherals.h/.cpp` - timer, ADC, and UART initialization
- `firmware/.vscode/arduino.json` - Arduino VS Code board and port settings
- `scope.py` - Python application entry point
- `balancoscopio/` - Python CLI configuration, packet decoding, acquisition
  state, signal analysis, trigger selection, and plotting modules
- `tests/` - Python tests and native C++ firmware tests
- `pyproject.toml` - Python dependencies
- `uv.lock` - locked Python environment

## Measurement limitations

The ADC provides 8-bit samples and a configurable reference voltage; achievable bandwidth depends on sampling rate and analog input conditioning. FFT peak estimates and trigger behavior are software-derived. Do not connect mains, unknown voltages or signals outside the Arduino input ratings directly to A0.

## Hardware

- Arduino Nano or compatible board based on the ATmega328P
- 16 MHz clock
- Analog input: pin A0
- Internal firmware test-signal output: pin D9
- UART/USB serial connection

Connect the signal to A0. The firmware uses pin D9 as a 1 kHz test-signal
output by default. It also configures A0 for an AVCC reference voltage.

Start with voltages within the Arduino input range (approximately 0 to 5 V).
Use an appropriate voltage divider or attenuation circuit for signals outside
that range.

## Firmware configuration

Firmware settings are compile-time constants in `firmware/config.h`:

```cpp
constexpr bool BURST = true;
constexpr uint16_t PRESCALER = 16;
constexpr uint32_t SIGNAL_FREQ = 1000;
constexpr uint32_t BAUD = 1000000;
```

- `BURST`: `true` collects a fixed block of 1024 samples; `false` streams blocks
  of 256 samples continuously.
- `PRESCALER`: ADC clock prescaler. Supported values are 16, 32, 64, and 128.
- `SIGNAL_FREQ`: frequency generated on D9 by Timer1.
- `BAUD`: UART baud rate. It must match `scope.py --baud`.

The ADC sample rate is calculated as:

```text
sample rate = 16,000,000 / (14 * PRESCALER)
```

| ADC prescaler | Approximate sample rate |
| --- | --- |
| 16 | 71.43 kS/s |
| 32 | 35.71 kS/s |
| 64 | 17.86 kS/s |
| 128 | 8.93 kS/s |

### Upload the firmware

Compile and upload with `make`:

```sh
make compile
make upload
```

The Makefile defaults to an ATmega328P Nano and `/dev/cu.usbserial-10`. Override
these when needed:

```sh
make upload PORT=/dev/cu.usbmodem1101
make compile FQBN=arduino:avr:nano:cpu=atmega328
```

The checked-in VS Code Arduino configuration also targets ATmega328P Nano
boards, but its port setting may need to be updated in
`firmware/.vscode/arduino.json`.

### Firmware tests

Run the host-native firmware unit tests with:

```sh
make test-firmware
```

These tests cover packet header encoding/checksums and sample interval
accounting. They run without an Arduino board and do not measure hardware
timing. `make compile` separately checks that the firmware builds for the
target board.

You can also use the Arduino IDE: open `firmware/firmware.ino`, select
**Arduino Nano**, processor **ATmega328P**, choose the serial port, and upload.

## Python application

The host application requires Python 3.14 or newer.

Using `uv`:

```sh
uv sync
uv run python scope.py
```

The application uses `/dev/cu.usbserial-10` by default on macOS. Pass
`--port` to override it.

### Trigger and display controls

The time-domain display uses a software trigger on the received samples. It
starts on a rising edge at half the ADC reference voltage, with the trigger
point one-quarter of the way from the left edge. Use the GUI controls to adjust
the trigger level, select rising or falling edges, and change the displayed
time window and voltage range. If no qualifying edge is available, the
waveform holds its last triggered trace while the spectrum and acquisition
statistics continue updating.

On macOS, serial devices commonly appear as `/dev/cu.usbserial-*` or
`/dev/cu.usbmodem*`. On Linux, they are usually `/dev/ttyUSB0` or
`/dev/ttyACM0`. Replace the port with the one assigned to the Arduino.

Without `uv`, create an environment and install the dependencies from
`pyproject.toml`:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install matplotlib numpy pyserial
python scope.py --port /dev/cu.usbserial-10
```

## Command-line options

```text
--port PORT       Serial device (default: /dev/cu.usbserial-10)
--baud BAUD       UART baud rate (default: 1000000)
--vref VOLTS      ADC reference voltage (default: 5.0)
--window-ms MS    Time-domain window in milliseconds (default: 5)
--max-freq HZ     Maximum frequency displayed in the spectrum (default: 20000)
```

Example:

```sh
uv run python scope.py \
  --port /dev/cu.usbserial-10 \
  --baud 1000000 \
  --vref 5.0 \
  --window-ms 5 \
  --max-freq 20000
```

For a stable voltage conversion, set `--vref` to the actual voltage present at
the ADC reference pin.
