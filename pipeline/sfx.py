"""Sound kit made from scratch in code (no licences needed): whoosh, pop, click and a calm tech music bed."""
import os
import wave

import numpy as np

from . import config

SR = 44100


def _write(path, x):
    x = np.clip(x, -1, 1)
    st = np.stack([x, x], axis=1) if x.ndim == 1 else x
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


def _lowpass(x, cutoff):
    """Cheap one-pole low-pass; cutoff may be an array (sweeps)."""
    cutoff = np.broadcast_to(np.asarray(cutoff, dtype=float), x.shape)
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.zeros_like(x)
    prev = 0.0
    for i in range(len(x)):
        prev = (1 - a[i]) * x[i] + a[i] * prev
        y[i] = prev
    return y


def whoosh(seconds=0.45, seed=1):
    rng = np.random.default_rng(seed)
    n = int(SR * seconds)
    t = np.linspace(0, 1, n)
    noise = rng.standard_normal(n)
    sweep = 300 + 5000 * np.sin(np.pi * t) ** 2
    y = _lowpass(noise, sweep) * np.sin(np.pi * t) ** 1.5
    return 0.6 * y / (np.abs(y).max() + 1e-9)


def pop(seconds=0.12):
    n = int(SR * seconds)
    t = np.arange(n) / SR
    f = 900 * np.exp(-t * 30) + 300
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 40)
    return 0.5 * y


def click(seconds=0.05):
    n = int(SR * seconds)
    t = np.arange(n) / SR
    rng = np.random.default_rng(3)
    return 0.35 * rng.standard_normal(n) * np.exp(-t * 180)


def music(seconds=64, bpm=96):
    """Soft, modern 'tech explainer' loop: pads + plucks + gentle beat. Loops cleanly (bar-aligned)."""
    beat = 60 / bpm
    bars = int(seconds / (beat * 4))
    n = int(SR * bars * 4 * beat)
    t = np.arange(n) / SR
    out = np.zeros(n)
    # A minor - F - C - G (one chord per bar)
    chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731
    bar_len = int(SR * 4 * beat)
    for b in range(bars):
        s, e = b * bar_len, (b + 1) * bar_len
        tt = t[s:e] - t[s]
        env = np.minimum(1, tt / 0.6) * np.minimum(1, (tt[-1] - tt) / 0.6 + 0.05)
        for m in chords[b % 4]:
            for det in (-0.08, 0.08):
                out[s:e] += 0.045 * np.sin(2 * np.pi * hz(m + 12 + det) * tt) * env
            out[s:e] += 0.06 * np.sin(2 * np.pi * hz(m - 12) * tt) * env  # warm low note
        # 8th-note pluck arpeggio
        notes = chords[b % 4] + [chords[b % 4][1] + 12]
        step = int(SR * beat / 2)
        for k in range(8):
            ps = s + k * step
            pt = np.arange(min(step * 2, n - ps)) / SR
            f = hz(notes[k % 4] + 24)
            out[ps:ps + len(pt)] += 0.035 * np.sin(2 * np.pi * f * pt) * np.exp(-pt * 9)
    # gentle kick on beats 1 and 3, soft hat on off-beats
    rng = np.random.default_rng(7)
    q = int(SR * beat)
    for k in range(bars * 4):
        ps = k * q
        if k % 2 == 0:
            kt = np.arange(int(SR * 0.25)) / SR
            kick = np.sin(2 * np.pi * np.cumsum(55 + 90 * np.exp(-kt * 35)) / SR) * np.exp(-kt * 14)
            out[ps:ps + len(kt)] += 0.22 * kick[: n - ps]
        hs = ps + q // 2
        if hs < n:
            ht = np.arange(min(int(SR * 0.05), n - hs)) / SR
            out[hs:hs + len(ht)] += 0.03 * rng.standard_normal(len(ht)) * np.exp(-ht * 90)
    out = _lowpass(out, 6000)
    return 0.8 * out / (np.abs(out).max() + 1e-9)


def build():
    """Writes the kit into video/public/sfx once per run."""
    d = os.path.join(config.PUBLIC_DIR, "sfx")
    os.makedirs(d, exist_ok=True)
    kit = {"whoosh.wav": whoosh(), "whoosh2.wav": whoosh(0.35, seed=5), "pop.wav": pop(), "click.wav": click(),
           "music.wav": music()}
    for name, x in kit.items():
        p = os.path.join(d, name)
        if not os.path.exists(p):
            _write(p, x)
    return {k: f"sfx/{k}" for k in kit}


if __name__ == "__main__":
    print(build())
