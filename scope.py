import argparse
import struct
import threading
import time
from collections import deque

import numpy as np
import serial
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

MAGIC = b'\xba\x1a\xc0\x54'
HEADER = struct.Struct('<4sIHBBHHH')


def packets(ser, stop):
    buf = bytearray()
    while not stop.is_set():
        buf.extend(ser.read(min(65536, ser.in_waiting or 1)))
        while True:
            start = buf.find(MAGIC)
            if start < 0:
                del buf[:-3]
                break
            del buf[:start]
            if len(buf) < HEADER.size:
                break
            _, seq, n, p, mode, ticks, late, checksum = HEADER.unpack_from(buf)
            if p not in (16, 32, 64, 128) or (mode, n) not in ((0, 256), (1, 1024)):
                del buf[0]
                yield None
                continue
            end = HEADER.size + n
            if len(buf) < end:
                break
            data = bytes(buf[HEADER.size:end])
            if (sum(data) + sum(buf[4:16])) & 0xffff != checksum:
                del buf[0]
                yield None
                continue
            del buf[:end]
            yield seq, p, mode, ticks, late, data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', default='/dev/cu.usbserial-10')
    ap.add_argument('--baud', type=int, default=1_000_000)
    ap.add_argument('--vref', type=float, default=5.0)
    ap.add_argument('--window-ms', type=float, default=5)
    ap.add_argument('--max-freq', type=float, default=20_000)
    args = ap.parse_args()
    stop = threading.Event()
    lock = threading.Lock()
    samples = deque(maxlen=16384)
    stats = dict(p=32, mode=0, rx=0., local=0., lost=0, bad=0, late=0, rejected=0, error='')
    ser = serial.Serial(args.port, args.baud, timeout=.05)

    def acquire():
        previous = None
        config = None
        count = 0
        start = time.monotonic()
        try:
            for packet in packets(ser, stop):
                with lock:
                    if packet is None:
                        stats['bad'] += 1
                        samples.clear()
                        continue
                    seq, p, mode, ticks, late, data = packet
                    n = len(data)
                    fs = 16e6 / (14*p)
                    expected = (n-1)/fs/4e-6
                    # Allow two timer ticks for endpoint quantization/polling jitter.
                    valid = late == 0 and abs(ticks-expected) <= 2
                    delta = (seq-previous) & 0xffffffff if previous is not None else 1
                    if delta != 1 or config != (p, mode) or mode:
                        samples.clear()
                    if 1 < delta < 0x80000000 and config == (p, mode):
                        stats['lost'] += delta-1
                    previous, config = seq, (p, mode)
                    stats.update(p=p, mode=mode, local=(n-1)/(ticks*4e-6) if ticks else 0.)
                    stats['late'] += late
                    if valid:
                        samples.extend(data)
                    else:
                        stats['rejected'] += 1
                        samples.clear()
                    count += n
                    now = time.monotonic()
                    if now-start >= 1:
                        stats['rx'] = count/(now-start)
                        count, start = 0, now
        except Exception as exc:
            with lock:
                stats['error'] = str(exc)
                samples.clear()

    thread = threading.Thread(target=acquire, daemon=True)
    thread.start()
    fig, (ax, spec) = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle('Balançoscópio v0.4')
    trace, = ax.plot([], [])
    spectrum, = spec.plot([], [])
    ax.set(xlabel='Time (ms)', ylabel='Voltage (V)', title='Time domain',
           xlim=(-args.window_ms, 0), ylim=(-.5, args.vref+.5))
    spec.set(xlabel='Frequency (Hz)', ylabel='Amplitude (V peak)', title='Frequency domain', ylim=(0, args.vref))
    ax.grid(alpha=.3); spec.grid(alpha=.3)
    info = spec.text(.98,.98,'', transform=spec.transAxes, va='top', ha='right', family='monospace', fontsize=9)
    fig.tight_layout()

    def update(_):
        with lock:
            v = np.array(samples, dtype=float)*args.vref/256
            s = stats.copy()
        fs = 16e6/(14*s['p'])
        spec.set_xlim(0, min(args.max_freq, fs/2))
        peak = float('nan')
        if len(v) >= 256:
            m = min(len(v), int(args.window_ms*fs/1000)+1)
            trace.set_data((np.arange(m)-m+1)*1000/fs, v[-m:])
            x = v[-8192:]
            w = np.hanning(len(x))
            amp = 2*np.abs(np.fft.rfft((x-x.mean())*w))/w.sum()
            amp[0] /= 2
            if len(x)%2 == 0: amp[-1] /= 2
            f = np.fft.rfftfreq(len(x), 1/fs)
            spectrum.set_data(f, amp)
            k = int(np.argmax(amp[1:]))+1
            if amp[k] > 1e-9:
                peak = f[k]
                if 0 < k < len(amp)-1:
                    a,b,c = np.log(np.maximum(amp[k-1:k+2], 1e-15))
                    den = a-2*b+c
                    if abs(den)>1e-12:
                        peak += np.clip(.5*(a-c)/den,-.5,.5)*fs/len(x)
        else:
            trace.set_data([], []); spectrum.set_data([], [])
        info.set_text(f"Mode: {'burst' if s['mode'] else 'continuous'} /{s['p']}\n"
                      f"ADC:   {fs/1000:8.2f} kS/s\n"
                      f"Local: {s['local']/1000:8.2f} kS/s\n"
                      f"RX:    {s['rx']/1000:8.2f} kS/s\n"
                      f"Peak:  {peak:8.2f} Hz\n"
                      f"N:     {min(len(v),8192):8d}\n"
                      f"Lost:  {s['lost']:8d}\nBad:   {s['bad']:8d}\n"
                      f"Late:  {s['late']:8d}\nReject:{s['rejected']:8d}\n" + s['error'])
        return trace, spectrum, info

    ani = FuncAnimation(fig, update, interval=50, blit=False, cache_frame_data=False)
    try:
        plt.show()
    finally:
        stop.set(); thread.join(timeout=1); ser.close()

if __name__ == '__main__':
    main()
