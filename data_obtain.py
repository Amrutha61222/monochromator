import argparse
import csv
import time
import random
import math
from collections import deque

try:
    from serial_comm import SerialConn
except Exception:
    SerialConn = None

import numpy as np

# --- simple moving-average smoother ---
def moving_average(arr, n=3):
    if n <= 1:
        return np.array(arr)
    return np.convolve(arr, np.ones(n)/n, mode='same')

def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--port", default="COM3", help="Serial port (windows COM3 or /dev/ttyUSB0)")
    p.add_argument("--baud", default=9600, type=int)
    p.add_argument("--mode", choices=["arduino","simulate"], default="arduino")
    p.add_argument("--outfile", default="../data/spectrum.csv")
    p.add_argument("--avg", default=3, type=int, help="samples to average per position")
    p.add_argument("--smooth", default=5, type=int, help="moving-average smoothing window")
    p.add_argument("--timeout", default=120, type=int, help="how long to wait (s) before quitting in arduino mode")
    return p.parse_args()

def simulate_intensity(wl):
    """Make a synthetic spectrum with two gaussian peaks for demo/testing."""
    # Two peaks at 435 and 546 nm (example Hg-like)
    def gauss(x, mu, sigma, a):
        return a * math.exp(-0.5*((x-mu)/sigma)**2)
    baseline = 0.05 + 0.0001*(wl-400)
    val = baseline + gauss(wl, 435, 6, 1.0) + gauss(wl, 546, 8, 0.8)
    # add small noise
    val += random.uniform(-0.02, 0.02)
    return max(0.0, val)

def record_rows(outfile, rows):
    with open(outfile, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["wavelength","intensity"])
        writer.writerows(rows)

def run_simulate(outfile, avg, smooth):
    wls = list(range(400, 701, 1))
    intensities = [simulate_intensity(w) for w in wls]
    # simple averaging and smoothing
    if avg > 1:
        kernel = np.ones(avg)/avg
        intensities = np.convolve(intensities, kernel, mode='same')
    intensities = moving_average(intensities, smooth)
    rows = list(zip(wls, [float("{:.6f}".format(v)) for v in intensities]))
    record_rows(outfile, rows)
    print(f"[simulate] Wrote {len(rows)} rows to {outfile}")

def run_arduino(port, baud, outfile, avg, smooth, timeout):
    if SerialConn is None:
        raise RuntimeError("serial_comm module not available")
    s = SerialConn(port, baud)
    s.open()
    print("[arduino] Listening on", port)
    start_time = time.time()
    rows = []
    # We'll collect N raw samples per POS (if we get only wavelength)
    collecting = False
    expected_samples = avg
    sample_buffer = deque(maxlen=expected_samples)
    last_wl = None
    while True:
        if time.time() - start_time > timeout:
            print("[arduino] Timeout reached, stopping.")
            break
        line = s.readline()
        if not line:
            # no data; small sleep to avoid busy loop
            time.sleep(0.05)
            continue
        # normalize/spaces
        parts = line.strip().split()
        if len(parts) == 0:
            continue
        # handle messages like:
        # POS 500
        # or
        # POS 500 0.123
        # DONE / SCAN_COMPLETE
        tok0 = parts[0].upper()
        if tok0 == "POS" and len(parts) >= 2:
            try:
                wl = float(parts[1])
            except:
                print("[arduino] invalid POS line:", line)
                continue
            intensity = None
            if len(parts) >= 3:
                # Arduino already sent intensity value
                try:
                    intensity = float(parts[2])
                except:
                    intensity = None
            if intensity is None:
                # if intensity not provided, we sample simulated values here
                # (replace this block with actual ADC reads if available)
                intensity = simulate_intensity(wl)
            # accumulate (could average multiple reads if real ADC used)
            sample_buffer.append(intensity)
            # if enough samples or if not using multiple samples, compute average
            if len(sample_buffer) >= expected_samples:
                avg_int = float(sum(sample_buffer)/len(sample_buffer))
                rows.append((wl, round(avg_int,6)))
                print(f"[logged] {wl:.1f} nm -> {avg_int:.6f}")
                sample_buffer.clear()
            else:
                # if expected_samples==1 this branch won't happen
                pass
            last_wl = wl
        elif tok0 in ("DONE","SCAN_COMPLETE"):
            print("[arduino] scan finished")
            break
        elif tok0 == "ERROR":
            print("[arduino] error from device:", line)
        else:
            # other messages printed for debugging
            print("[arduino] msg:", line)

    # apply final smoothing to logged intensities
    if rows:
        wls = [r[0] for r in rows]
        ints = [r[1] for r in rows]
        ints_smooth = moving_average(ints, smooth) if smooth > 1 else ints
        final_rows = list(zip(wls, [float("{:.6f}".format(v)) for v in ints_smooth]))
        record_rows(outfile, final_rows)
        print(f"[arduino] Wrote {len(final_rows)} rows to {outfile}")
    else:
        print("[arduino] No rows recorded.")
    s.close()

if __name__ == "__main__":
    args = parse_args()
    if args.mode == "simulate":
        run_simulate(args.outfile, args.avg, args.smooth)
    else:
        run_arduino(args.port, args.baud, args.outfile, args.avg, args.smooth, args.timeout)