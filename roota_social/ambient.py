"""Soft ambient music bed for the teaching channel, generated fresh for every lesson.

Educational reels use quiet, airy textures under the voice, not beats: slow pad chords, a faint high
shimmer, a little air, lots of reverb. This makes exactly that from sine/triangle voices, so there is
nothing to license and every lesson gets its own chord progression and key.
"""
from __future__ import annotations

import hashlib
import wave
from pathlib import Path

import numpy as np

SR = 48_000

# calm progressions as semitone offsets from the key root (chord tones), 4 chords that loop
PROGRESSIONS = [
    [[0, 4, 7, 11], [9, 12, 16, 19], [2, 5, 9, 12], [5, 9, 12, 16]],      # Imaj7  vi7  ii7  IVmaj7
    [[0, 7, 14, 16], [5, 12, 16, 21], [9, 16, 19, 24], [7, 14, 17, 23]],   # open, airy voicings
    [[9, 12, 16, 19], [5, 9, 12, 16], [0, 4, 7, 11], [7, 11, 14, 17]],     # vi  IV  I  V
    [[2, 5, 9, 12], [7, 11, 14, 17], [0, 4, 7, 11], [0, 4, 9, 12]],       # ii  V  I  I6
    [[0, 4, 7, 14], [-3, 4, 7, 12], [-7, 5, 9, 12], [-5, 2, 7, 11]],       # I  vi  IV  V (wide)
]
KEYS = [55, 57, 58, 60, 62, 64]          # G3 A3 Bb3 C4 D4 E4 (MIDI) as chord roots


def _hz(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def _reverb(x: np.ndarray, seconds: float, rng: np.random.Generator) -> np.ndarray:
    n = int(SR * seconds)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t * 6.9 / seconds)          # -60 dB at `seconds`
    ir[: int(SR * 0.02)] *= np.linspace(0, 1, int(SR * 0.02))
    ir = np.convolve(ir, np.ones(8) / 8, mode="same")                 # darken the tail a little
    ir /= np.sqrt((ir ** 2).sum())
    size = 1 << int(np.ceil(np.log2(len(x) + n)))
    y = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), size)[: len(x)]
    return y


def make_bed(total: float, seed: str, out: Path) -> Path:
    """Write a stereo wav of `total` seconds of calm ambient pad."""
    h = int(hashlib.md5(seed.encode()).hexdigest()[:8], 16)
    rng = np.random.default_rng(h)
    prog = PROGRESSIONS[h % len(PROGRESSIONS)]
    root = KEYS[(h // 7) % len(KEYS)]
    chord_len = 7.0 + (h % 3)                                          # 7-9 s per chord
    n = int(SR * (total + 1.0))
    t = np.arange(n) / SR
    pad = np.zeros(n)
    shimmer = np.zeros(n)
    bass = np.zeros(n)
    k = 0
    start = -1.5
    while start < total + 1:
        chord = prog[k % len(prog)]
        a, b = max(0, int(SR * start)), min(n, int(SR * (start + chord_len + 3.0)))
        if b > a:
            seg = t[a:b] - start
            L = chord_len + 3.0
            env = np.sin(np.pi * np.clip(seg / L, 0, 1)) ** 1.6                       # slow swell in and out
            for j, off in enumerate(chord):
                f = _hz(root + off)
                ph = rng.uniform(0, 2 * np.pi, 3)
                det = [1.0, 1.0031, 0.9972]
                voice = sum(np.sin(2 * np.pi * f * d * seg + p) for d, p in zip(det, ph)) / 3
                voice += 0.12 * np.sin(2 * np.pi * 2 * f * seg + ph[0])                 # a soft 2nd harmonic
                lfo = 0.75 + 0.25 * np.sin(2 * np.pi * rng.uniform(0.05, 0.12) * seg + ph[1])
                pad[a:b] += voice * env * lfo * (0.9 if j == 0 else 0.7)
                if j in (1, 3):                                                         # airy shimmer 2 octaves up
                    sh = np.sin(2 * np.pi * f * 4 * seg + ph[2]) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.21 * seg + ph[0]))
                    shimmer[a:b] += sh * env
            fb = _hz(root + chord[0] - 12)
            bass[a:b] += np.sin(2 * np.pi * fb * seg) * env
        start += chord_len
        k += 1
    air = np.convolve(rng.standard_normal(n), np.ones(3) / 3, mode="same")
    air = air - np.convolve(air, np.ones(40) / 40, mode="same")                         # keep only the hiss
    air *= 0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t)
    dry = pad / 4 + shimmer * 0.11 + bass * 0.08 + air * 0.012
    left = 0.55 * dry + 0.45 * _reverb(dry, 3.8, rng)
    right = 0.55 * dry + 0.45 * _reverb(dry, 3.8, rng)
    st = np.stack([left, right], 1)[: int(SR * total)]
    fade = int(SR * 2.0)
    st[:fade] *= np.linspace(0, 1, fade)[:, None]
    st[-fade:] *= np.linspace(1, 0, fade)[:, None]
    st /= np.abs(st).max() + 1e-9
    st *= 0.5
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype("<i2").tobytes())
    return out
