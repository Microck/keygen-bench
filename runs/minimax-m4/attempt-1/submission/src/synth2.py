"""Tonal voices with baked delayed vibrato (time-varying additive synthesis)."""
import numpy as np
from synth import SR, TAU, _t, fade, normalize, reverb


def _vib_env(t, delay, ramp):
    x = np.clip((t - delay) / ramp, 0.0, 1.0)
    return np.sin(0.5 * np.pi * x) ** 2


def vib_additive(f0, dur, voices, amp_fn, fmax=13000.0, vib_rate=5.6, vib_cents=13.0,
                 vib_delay=0.22, vib_ramp=0.35, bright=5200.0):
    """voices: list of (detune_hz, gain, vib_phase). amp_fn(k, f) -> harmonic amplitude."""
    t = _t(dur)
    ve = _vib_env(t, vib_delay, vib_ramp)
    kmax = int(min(fmax, 0.45 * SR) // f0)
    out = np.zeros_like(t)
    for off, g, vp in voices:
        f = (f0 + off) * 2.0 ** (vib_cents / 1200.0 * ve * np.sin(TAU * vib_rate * t + vp))
        ph = TAU * np.cumsum(f) / SR
        for k in range(1, kmax + 1):
            a = amp_fn(k, f0 + off)
            if abs(a) < 1e-6:
                continue
            out += g * a * np.sin(k * ph + 0.3 * k)
    return out


def pulse_soft(p, cutoff, order=4):
    return lambda k, f: (2.0 / (k * np.pi)) * np.sin(k * np.pi * p) / (1.0 + (k * f / cutoff) ** order)


def saw_soft(cutoff, order=4):
    return lambda k, f: (2.0 / (k * np.pi)) * (1 if k % 2 else -1) / (1.0 + (k * f / cutoff) ** order)


def lead(dur=2.6, f0=523.2511, p=0.27, bright=6400.0, vib_cents=13.0, vib_rate=5.6):
    voices = [(0.0, 1.0, 0.0), (2.0, 0.55, 1.7), (-3.0, 0.5, 3.9)]
    x = vib_additive(f0, dur, voices, pulse_soft(p, bright), vib_cents=vib_cents, vib_rate=vib_rate)
    x += 0.3 * vib_additive(f0, dur, [(-1.0, 1.0, 2.2)], saw_soft(bright * 0.7), vib_cents=vib_cents, vib_rate=vib_rate)
    t = _t(dur)
    amp = (1.0 - np.exp(-t / 0.003)) * (0.64 + 0.36 * np.exp(-t / 0.4))
    x = np.tanh(1.05 * x * amp / 1.5)
    return fade(normalize(x, 0.9), 0.001, 0.3)


def harm(dur=2.4, f0=523.2511):
    """Softer, darker companion voice for harmony lines (50% pulse + triangle)."""
    voices = [(0.0, 1.0, 0.5), (-2.0, 0.6, 2.9), (3.0, 0.45, 4.4)]
    x = vib_additive(f0, dur, voices, pulse_soft(0.5, 3400.0, 3), vib_cents=9.0, vib_rate=5.2, vib_delay=0.3)
    t = _t(dur)
    x += 0.5 * np.sin(TAU * f0 * t) + 0.2 * np.sin(TAU * 2 * f0 * t + 0.4)
    amp = (1.0 - np.exp(-t / 0.005)) * (0.66 + 0.34 * np.exp(-t / 0.45))
    x = np.tanh(1.0 * x * amp / 1.4)
    return fade(normalize(x, 0.85), 0.001, 0.3)


def chip(dur=1.6, f0=523.2511):
    """Plain square-wave voice for the solo (no vibrato, slight octave shimmer)."""
    t = _t(dur)
    x = vib_additive(f0, dur, [(0.0, 1.0, 0.0)], pulse_soft(0.5, 9000.0), vib_cents=0.0, fmax=9000.0)
    x += 0.2 * vib_additive(2 * f0, dur, [(0.0, 1.0, 0.0)], pulse_soft(0.25, 9000.0), vib_cents=0.0, fmax=9000.0)
    amp = (1.0 - np.exp(-t / 0.0015)) * (0.72 + 0.28 * np.exp(-t / 0.25))
    return fade(normalize(x, 0.85), 0.0008, 0.2)
