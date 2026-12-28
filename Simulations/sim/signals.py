"""From the true motion to the three curves of the report: acceleration, rotation speed and vibration.

acceleration   all three axes together, as an IMU feels it (1 g when standing still), after the 1.9 kHz filter of the chips
rotation       all three axes together, in turns per second
vibration      everything in the acceleration that is faster than 10 Hz, and its strength over 50 ms (g rms)
"""
import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, filtfilt, sosfiltfilt, welch

G = 9.81
FILTER, SLOW = 1920, 10                        # Hz
BANDS = 10 ** np.arange(1.0, 3.75, 0.1)        # Hz, limits of the frequency bands: a third of an octave wide


def felt(m):
    """What the IMU feels on each axis, in g, after its filter (2nd order, 1.9 kHz).

    The filter runs forwards and backwards, so nothing is late. 1.247 puts the loss of 3 dB back to 1.9 kHz after both runs.
    """
    b, a = butter(2, 1.247 * FILTER, fs=1 / float(m["dt"]))
    return filtfilt(b, a, np.asarray(m["acc"], float), axis=0) / G


def shaking(m):
    """The fast part of it on each axis, in g."""
    fs = 1 / float(m["dt"])
    return sosfiltfilt(butter(2, SLOW, "highpass", fs=fs, output="sos"), felt(m), axis=0)


def strength(fast, fs, over=0.05):
    """g rms of all axes together over the last moments."""
    return np.sqrt(np.maximum(uniform_filter1d((fast ** 2).sum(1), max(int(over * fs), 1)), 0))


def turning(m):
    """Turns per second on each axis."""
    return np.asarray(m["gyr"], float) / (2 * np.pi)


def bands(fast, fs):
    """Strength in each frequency band (g rms, all axes), the strongest frequency and the one below which 90 % lies."""
    f, p = welch(fast, fs, nperseg=min(len(fast), int(0.5 * fs)), axis=0)
    p, df = p.sum(1), f[1]
    power = np.array([p[(f >= a) & (f < b)].sum() * df for a, b in zip(BANDS[:-1], BANDS[1:])])
    on = f >= SLOW
    grow = np.cumsum(p[on])
    return np.sqrt(power), float(np.sqrt(BANDS[:-1] * BANDS[1:])[power.argmax()]), float(f[on][np.searchsorted(grow, 0.9 * grow[-1])])
