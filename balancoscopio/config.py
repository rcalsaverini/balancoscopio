import argparse
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    port: str
    baud: int
    vref: float
    window_ms: float
    max_freq: float


def parse_args() -> Settings:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default="/dev/cu.usbserial-10")
    parser.add_argument("--baud", type=int, default=1_000_000)
    parser.add_argument("--vref", type=float, default=5.0)
    parser.add_argument("--window-ms", type=float, default=5)
    parser.add_argument("--max-freq", type=float, default=20_000)
    return Settings(**vars(parser.parse_args()))
