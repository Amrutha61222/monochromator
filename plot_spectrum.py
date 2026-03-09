
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import argparse

def find_peaks_simple(y, threshold=0.1, min_dist=3):
    """
    Very simple peak detection:
     - local maxima higher than neighbors and above (threshold * max(y))
     - min_dist enforces minimum index distance between peaks
    """
    peaks = []
    maxy = max(y) if len(y) else 0.0
    cutoff = threshold * maxy
    for i in range(1, len(y)-1):
        if y[i] > y[i-1] and y[i] > y[i+1] and y[i] >= cutoff:
            if not peaks or (i - peaks[-1]) >= min_dist:
                peaks.append(i)
    return peaks

def plot_file(path, show=True, save=None):
    df = pd.read_csv(path)
    wl = df['wavelength'].to_numpy()
    inten = df['intensity'].to_numpy()
    plt.figure(figsize=(8,4.5))
    plt.plot(wl, inten, linewidth=1)
    plt.xlabel("Wavelength (nm)")
    plt.ylabel("Intensity (a.u.)")
    plt.title("Spectrum")
    # detect peaks
    peaks = find_peaks_simple(inten, threshold=0.12, min_dist=4)
    for p in peaks:
        plt.plot(wl[p], inten[p], 'ro')
        plt.text(wl[p], inten[p]*1.05, f"{wl[p]:.0f} nm", ha='center', fontsize=8)
    if save:
        plt.savefig(save, dpi=200, bbox_inches='tight')
        print("[plot] saved to", save)
    if show:
        plt.show()
    else:
        plt.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--infile", default="../data/spectrum.csv")
    parser.add_argument("--save", help="filename to save PNG (optional)")
    parser.add_argument("--no-show", action="store_true")
    args = parser.parse_args()
    plot_file(args.infile, show=not args.no_show, save=args.save)