"""Song engine: arrangement -> instrumental + vocals + charts + effect timeline.
Vocals and charts come from the same phrase list, so arrows match the voice."""
import math
import os
import random
import subprocess
import tempfile
import wave

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 44100
MINOR = [0, 2, 3, 5, 7, 8, 10]
CHORDS = {"i": (0, 3, 7), "iv": (5, 8, 12), "v": (7, 10, 14), "V": (7, 11, 14), "VI": (8, 12, 15),
          "III": (3, 7, 10), "VII": (10, 14, 17), "II": (1, 5, 8)}
VOWELS = {"ah": (800, 1150, 2900), "oo": (350, 600, 2700), "eh": (530, 1840, 2480),
          "ee": (300, 2200, 3000), "oh": (450, 800, 2830)}
_rng = np.random.default_rng(42)


# ------------------------------------------------------------------ helpers
def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def sos(kind, f, order=2):
    if isinstance(f, (list, tuple)):
        f = [min(max(x, 20), SR / 2 - 200) for x in f]
    else:
        f = min(max(f, 20), SR / 2 - 200)
    return butter(order, f, btype=kind, fs=SR, output="sos")


def filt(x, kind, f, order=2):
    return sosfilt(sos(kind, f, order), x)


def env(n, a=0.005, r=0.05, decay=None):
    e = np.ones(n)
    ai, ri = min(n, int(a * SR)), min(n, int(r * SR))
    if ai:
        e[:ai] = np.linspace(0, 1, ai)
    if decay:
        e *= np.exp(-np.arange(n) / SR / decay)
    if ri:
        e[-ri:] *= np.linspace(1, 0, ri)
    return e


def saw(f, n, detune=0.0, phase=0.0):
    ph = (np.arange(n) * f * (1 + detune) / SR + phase) % 1
    return 2 * ph - 1


def pulse(f, n, duty=0.5):
    ph = (np.arange(n) * f / SR) % 1
    return np.where(ph < duty, 1.0, -1.0)


def sine(f, n):
    return np.sin(2 * np.pi * f * np.arange(n) / SR)


class Bus:
    def __init__(self, seconds):
        self.x = np.zeros((int(seconds * SR) + SR * 3, 2))

    def add(self, t, sig, gain=1.0, pan=0.0):
        i = int(t * SR)
        if i >= len(self.x) or len(sig) == 0:
            return
        j = min(len(self.x), i + len(sig))
        s = sig[: j - i] * gain
        if s.ndim == 1:
            l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
            self.x[i:j, 0] += s * l * 1.414
            self.x[i:j, 1] += s * r * 1.414
        else:
            self.x[i:j] += s


# ------------------------------------------------------------------ drums
def kick():
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = 45 + 120 * np.exp(-t * 28)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)
    click = _rng.uniform(-1, 1, n) * np.exp(-t * 300) * 0.3
    return np.tanh((body + click) * 1.6)


def snare():
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    noise = filt(_rng.uniform(-1, 1, n), "bandpass", [1200, 9000]) * np.exp(-t * 16)
    tone = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 30)
    return noise * 1.2 + tone * 0.6


def clap():
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    e = sum(np.exp(-np.maximum(0, t - d) * 60) * (t >= d) for d in (0, 0.012, 0.024)) + np.exp(-t * 12) * 0.5
    return filt(_rng.uniform(-1, 1, n), "bandpass", [900, 5000]) * e * 0.8


def hat(open_=False):
    n = int((0.25 if open_ else 0.05) * SR)
    t = np.arange(n) / SR
    return filt(_rng.uniform(-1, 1, n), "highpass", 7000) * np.exp(-t * (14 if open_ else 80))


def crash():
    n = int(2.0 * SR)
    t = np.arange(n) / SR
    return filt(_rng.uniform(-1, 1, n), "highpass", 4000) * np.exp(-t * 2.2)


def boom():
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    f = 30 + 70 * np.exp(-t * 5)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.5)


def riser(dur):
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    noise = filt(_rng.uniform(-1, 1, n), "highpass", 1500) * t ** 2
    f = 200 * (8 ** t)
    tone = saw(1, n) * 0 + np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25 * t
    return (noise * 0.5 + tone) * env(n, 0.01, 0.01)


# ------------------------------------------------------------------ synths
def pad(notes, dur):
    n = int(dur * SR)
    L = np.zeros(n)
    R = np.zeros(n)
    for m in notes:
        f = hz(m)
        L += saw(f, n, -0.006) + saw(f, n, 0.004, 0.3)
        R += saw(f, n, 0.006, 0.6) + saw(f, n, -0.003, 0.1)
    e = env(n, 0.35, 0.4)
    L = filt(L, "lowpass", 1700) * e
    R = filt(R, "lowpass", 1700) * e
    return np.stack([L, R], 1) / (len(notes) * 2)


def pluck_bass(m, dur):
    n = int(dur * SR)
    s = saw(hz(m), n) + 0.6 * sine(hz(m), n)
    return filt(s, "lowpass", 700) * env(n, 0.003, 0.03, decay=0.25)


def drive_bass(m, dur):
    n = int(dur * SR)
    s = saw(hz(m), n, 0.003) + saw(hz(m), n, -0.004, 0.5) + 1.2 * sine(hz(m), n)
    return np.tanh(filt(s, "lowpass", 900) * 1.4) * env(n, 0.004, 0.03)


def wobble_bass(m, dur, rate):
    n = int(dur * SR)
    f = hz(m)
    raw = saw(f, n, 0.004) + saw(f, n, -0.004, 0.3) + pulse(f / 2, n, 0.5) * 0.5
    dark = filt(raw, "lowpass", 250)
    bright = filt(raw, "lowpass", 2400)
    lfo = 0.5 - 0.5 * np.cos(2 * np.pi * rate * np.arange(n) / SR)
    sub = sine(f / 2, n) * 0.9
    return np.tanh((dark * (1 - lfo) + bright * lfo) * 1.3 + sub) * env(n, 0.004, 0.04)


def arp_note(m, dur):
    n = int(dur * SR)
    return filt(pulse(hz(m), n, 0.25), "lowpass", 4000) * env(n, 0.002, 0.03, decay=0.12)


def stab(notes, dur):
    n = int(dur * SR)
    s = sum(saw(hz(m), n, d) for m in notes for d in (-0.008, 0, 0.008))
    return filt(s, "lowpass", 3800) * env(n, 0.003, 0.05, decay=0.12) / (len(notes) * 3)


def bell(m, dur):
    n = int(dur * SR)
    f = hz(m)
    s = sine(f, n) + 0.35 * sine(f * 2.0, n) + 0.12 * sine(f * 3.01, n)
    return s * env(n, 0.002, 0.1, decay=0.5)


def keys(m, dur):
    n = int(dur * SR)
    f = hz(m)
    trem = 1 + 0.15 * np.sin(2 * np.pi * 5 * np.arange(n) / SR)
    s = sine(f, n) + 0.3 * sine(2 * f, n) + 0.08 * sine(3 * f, n)
    return s * env(n, 0.004, 0.2, decay=0.9) * trem


def reverb(x, seconds=2.2, mix=0.25):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = np.stack([_rng.normal(0, 1, n), _rng.normal(0, 1, n)], 1) * np.exp(-t * 3.2)[:, None]
    ir = np.stack([filt(ir[:, 0], "lowpass", 5000), filt(ir[:, 1], "lowpass", 5000)], 1)
    ir /= np.sqrt((ir ** 2).sum(0))
    wet = np.stack([fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in (0, 1)], 1)
    return x + wet * mix


# ------------------------------------------------------------------ horror sfx
def knock():
    """Three knocks on a wooden door."""
    n = int(1.2 * SR)
    out = np.zeros(n)
    for k, d in enumerate((0.0, 0.22, 0.44)):
        i = int(d * SR)
        m = int(0.18 * SR)
        t = np.arange(m) / SR
        thump = np.sin(2 * np.pi * (95 - 30 * t / 0.18) * t) * np.exp(-t * 28)
        wood = filt(_rng.uniform(-1, 1, m), "bandpass", [300, 1400]) * np.exp(-t * 45)
        out[i:i + m] += (thump + wood * 0.8) * (1 - k * 0.1)
    return out


def creak(dur=1.6):
    """Slow door creak: stick-slip pulses through a wooden body."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 70 + 40 * np.sin(2 * np.pi * 0.7 * t) + 15 * _rng.standard_normal(n).cumsum() / np.sqrt(n)
    ph = np.cumsum(np.maximum(f, 20)) / SR
    src = (ph % 1 < 0.08).astype(float)
    body = sum(g * filt(src, "bandpass", [fc * 0.9, fc * 1.1]) for fc, g in ((620, 1), (1250, 0.7), (2400, 0.4)))
    return body * env(n, 0.15, 0.3) * 3


def whisper(dur=1.8):
    n = int(dur * SR)
    out = np.zeros(n)
    noise = _rng.uniform(-1, 1, n)
    seg = int(0.16 * SR)
    for i in range(0, n - seg, seg):
        F = VOWELS[["ee", "ah", "oo", "eh", "oh"][_rng.integers(5)]]
        chunk = noise[i:i + seg]
        s = sum(g * filt(chunk, "bandpass", [fr * 0.85, fr * 1.15]) for fr, g in zip(F, (0.6, 1, 0.7)))
        out[i:i + seg] += s * np.hanning(seg) * _rng.uniform(0.3, 1)
    return filt(out, "highpass", 500) * env(n, 0.2, 0.4) * 2


def static(dur=0.5):
    n = int(dur * SR)
    return filt(_rng.uniform(-1, 1, n), "bandpass", [800, 7000]) * env(n, 0.005, 0.05)


def tv_click():
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    whine = np.sin(2 * np.pi * 15700 * t) * np.exp(-t * 4) * 0.15
    pop = np.sin(2 * np.pi * 60 * t) * np.exp(-t * 30)
    return whine + pop + static(0.6) * np.exp(-t * 20)


def thunk():
    """The bat landing: a deep body hit, a woody crack and a ringing in the ears."""
    n = int(2.2 * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * (55 + 90 * np.exp(-t * 30)) * t) * np.exp(-t * 9)
    crack = filt(_rng.uniform(-1, 1, n), "bandpass", [900, 4200]) * np.exp(-t * 60) * 1.6
    knock_ = filt(_rng.uniform(-1, 1, n), "lowpass", 300) * np.exp(-t * 14) * 2.5
    ring = np.sin(2 * np.pi * 3100 * t) * 0.07 * np.clip(t / 0.2, 0, 1) * np.exp(-t * 1.1)
    x = np.tanh((body + crack + knock_) * 1.8) + ring
    return np.stack([x, x], 1) * 0.9


def tick():
    n = int(0.04 * SR)
    t = np.arange(n) / SR
    return filt(_rng.uniform(-1, 1, n), "bandpass", [2500, 6000]) * np.exp(-t * 160)


def drone(notes, dur):
    n = int(dur * SR)
    r = notes[0] - 12
    s = saw(hz(r), n, 0.0) + saw(hz(r), n, 0.004, 0.4) + 0.7 * saw(hz(r + 7), n, -0.003, 0.2)
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 0.15 * np.arange(n) / SR)
    s = filt(s, "lowpass", 420) * lfo
    return np.stack([s, np.roll(s, 300)], 1) * env(n, 0.8, 0.8)[:, None] * 0.5


SFX = {"knock": knock, "creak": creak, "whisper": whisper, "static": static, "click": tv_click}


# ------------------------------------------------------------------ post fx
def warble(x, i0, i1, depth):
    """Wobbly VHS tape: a slowly varying delay bends the pitch."""
    seg = x[i0:i1]
    n = len(seg)
    t = np.arange(n) / SR
    ramp = np.linspace(0.3, 1, n)
    d = depth * ramp * (0.6 * np.sin(2 * np.pi * 0.6 * t) + 0.4 * np.sin(2 * np.pi * 1.7 * t + 1)) * SR * 0.004
    idx = np.clip(np.arange(n) - d - depth * SR * 0.004, 0, n - 1)
    x[i0:i1] = np.stack([np.interp(idx, np.arange(n), seg[:, c]) for c in (0, 1)], 1)


def tape_stop(x, i0, dur):
    n = int(dur * SR)
    rate = np.linspace(1, 0, n) ** 1.5
    pos = i0 + np.cumsum(rate)
    seg = np.stack([np.interp(pos, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
    x[i0:i0 + n] = seg * np.linspace(1, 0.2, n)[:, None]
    x[i0 + n:i0 + n + int(0.3 * SR)] = 0


def stutter(x, i, slice_len, repeats):
    piece = x[i:i + slice_len].copy()
    for k in range(1, repeats):
        a = i + k * slice_len
        x[a:a + slice_len] = piece[: len(x[a:a + slice_len])] * (1 - 0.1 * k)


def crush(x, i0, i1, bits=6, hold=4):
    seg = x[i0:i1]
    q = 2 ** (bits - 1)
    held = np.repeat(seg[::hold], hold, axis=0)[: len(seg)]
    x[i0:i1] = seg * 0.4 + np.round(held * q) / q * 0.6


# ------------------------------------------------------------------ voices
def voice_synth(m, dur, kind, idx):
    """Sung note: a source shaped by vowel formants.
    kind: bf (bright beeps), tv (radio voice), shadow (breathy, low),
    doppel (Boyfriend's own voice, an octave down and broken)."""
    n = max(int(dur * SR), int(0.06 * SR))
    t = np.arange(n) / SR
    if kind == "shadow":
        m -= 12
    f0 = hz(m)
    scoop = 1 - 0.06 * np.exp(-t / 0.03)
    vib = 1 + 0.012 * np.sin(2 * np.pi * 5.6 * t) * np.clip((t - 0.18) / 0.15, 0, 1)
    f = f0 * scoop * vib
    ph = np.cumsum(f) / SR
    if kind == "tv":
        vow = ["oh", "ah", "oh", "eh"][idx % 4]
        src = 2 * (ph % 1) - 1
    elif kind == "shadow":
        vow = ["oo", "oh", "ah", "oo"][idx % 4]
        src = (2 * (ph % 1) - 1) * 0.5 + _rng.normal(0, 0.6, n)
    else:
        vow = ["eh", "ah", "ee", "ah"][idx % 4]
        src = np.where((ph % 1) < 0.32, 1.0, -1.0)
        if kind == "doppel":
            ph2 = np.cumsum(f * 0.5 * (1 + 0.004 * np.sin(2 * np.pi * 3 * t))) / SR
            src = src * 0.5 + np.where((ph2 % 1) < 0.32, 1.0, -1.0)
    F = VOWELS[vow]
    out = sum(g * filt(src, "bandpass", [fr * 0.88, fr * 1.12]) for fr, g in zip(F, (1.0, 0.7, 0.3)))
    out += 0.15 * filt(src, "lowpass", 600)
    k = min(n, int(0.012 * SR))
    out[:k] += filt(_rng.uniform(-1, 1, k), "highpass", 2500) * 0.5
    if kind == "tv":
        out = filt(out, "bandpass", [350, 3200], 3) * 1.6 + _rng.normal(0, 0.05, n)
        out *= 1 + 0.3 * np.sin(2 * np.pi * 50 * t)
    elif kind == "doppel":
        out = np.tanh(out * 4) * 0.6
        out *= 1 - 0.35 * (np.sin(2 * np.pi * 73 * t) > 0)        # ring-mod chop
        q = 24
        out = np.repeat(np.round(out[::3] * q) / q, 3)[:n]
    elif kind == "shadow":
        out = out * 1.4
    e = env(n, 0.012 if kind != "shadow" else 0.06, min(0.07, dur * 0.3))
    if dur > 0.5:
        e *= np.linspace(1, 0.75, n)
    return out * e



# vowels each singer cycles through, note by note (picked so phrases don't loop too obviously)
BF_VOWELS = ["ah", "eh", "ee", "ah", "oh", "ay", "ih", "ah", "oo", "eh", "eye", "aa"]
SHADOW_VOWELS = ["oo", "oh", "ah", "er", "aw", "oo", "uh", "eh", "ow", "oh", "ee", "er"]


def voice(m, dur, kind, idx):
    """Sung note.  bf and shadow use the chromatic voices (chromatic.py),
    doppel is the shadow voice doubled an octave down and broken up,
    tv keeps the old radio voice from voice_synth()."""
    import chromatic
    if kind == "tv":
        return voice_synth(m, dur, kind, idx)
    dur = max(dur, 0.08)
    if kind == "bf":
        return chromatic.sing(m, BF_VOWELS[idx % len(BF_VOWELS)], dur, "bf", SR) * 1.6
    if kind == "marvin":      # placeholder: a low, plain voice
        return chromatic.sing(m - 12, BF_VOWELS[idx % len(BF_VOWELS)], dur, "bf", SR) * 1.6
    vow = SHADOW_VOWELS[idx % len(SHADOW_VOWELS)]
    if kind == "shadow":
        return chromatic.sing(m - 12, vow, dur, "shadow", SR) * 1.6
    # doppel: the shadow voice plus itself an octave lower, crushed and chopped
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = chromatic.sing(m, vow, dur, "shadow", SR)[:n] + 0.7 * chromatic.sing(m - 12, vow, dur, "shadow", SR)[:n]
    out = np.tanh(out * 3) * 0.7
    out *= 1 - 0.3 * (np.sin(2 * np.pi * 73 * t[: len(out)]) > 0)    # ring-mod chop
    q = 24
    out = np.repeat(np.round(out[::3] * q) / q, 3)[: len(out)]
    return out * 1.3


# ------------------------------------------------------------------ arrangement
class Song:
    def __init__(self, title, folder, bpm, root, vroot, seed, opp_voice="tv", dist=False):
        self.title, self.folder, self.bpm = title, folder, bpm
        self.voices = {"opp": opp_voice, "bf": "bf"}
        self.dist = dist
        self.root = root            # pitch class of the key, e.g. 9 = A
        self.vroot = vroot          # MIDI note of vocal scale degree 0
        self.spb = 60 / bpm
        self.sections = []          # dicts
        self.phrases = []           # (who, abs_time, notes)
        self.rng = random.Random(seed)
        self.bar = 0

    # time helpers
    def tbar(self, bar):
        return bar * 4 * self.spb

    def deg(self, d):
        o, i = divmod(d, 7)
        return self.vroot + 12 * o + MINOR[i]

    def chord(self, name, low=52):
        base = (self.root + 0) % 12
        notes = [base + x for x in CHORDS[name]]
        while notes[0] < low:
            notes = [x + 12 for x in notes]
        while notes[0] >= low + 12:
            notes = [x - 12 for x in notes]
        return notes

    def bass_root(self, name):
        r = (self.root + CHORDS[name][0]) % 12 + 24
        return r if r >= 28 else r + 12

    # arrangement
    def section(self, kind, bars, chords, intensity, **kw):
        s = dict(kind=kind, start=self.bar, bars=bars, chords=(chords * bars)[:bars], intensity=intensity)
        s.update(kw)
        self.sections.append(s)
        self.bar += bars
        return s

    def sing(self, who, motif, bar, transpose=0, harmony=False):
        notes = [(slot, ln, d + transpose) for slot, ln, d in motif]
        self.phrases.append(dict(who=who, bar=bar, notes=notes, harmony=harmony))

    def vary(self, motif):
        r = self.rng
        out = list(motif)
        lift = 2 if r.random() < 0.3 else 0
        for i in range(len(out)):
            s, l, d = out[i]
            d += lift
            if i >= len(out) - 2 or r.random() < 0.18:
                d += r.choice([-2, -1, 1, 2])
            out[i] = (s, l, d)
        return out

    def trade(self, start, motifs, each_bars=2, first="opp"):
        """Opponent sings a motif, player answers with a variation."""
        b = start
        for m in motifs:
            other = "bf" if first == "opp" else "opp"
            self.sing(first, m, b)
            self.sing(other, self.vary(m), b + each_bars)
            b += each_bars * 2

    def duet(self, start, motifs, each_bars=2):
        b = start
        for m in motifs:
            self.sing("bf", m, b)
            self.sing("opp", [(s, l, d - 2) for s, l, d in m], b, harmony=True)  # Lumen a third below
            b += each_bars

    # -------------------------------------------------------------- notes
    def note_list(self, who):
        out = []
        for ph in self.phrases:
            if ph["who"] != who:
                continue
            t0 = self.tbar(ph["bar"])
            for i, (slot, ln, d) in enumerate(ph["notes"]):
                out.append(dict(t=t0 + slot * self.spb / 4, len=ln * self.spb / 4, slot=slot, slots=ln,
                                m=self.deg(d), first=(i == 0), idx=i))
        out.sort(key=lambda n: n["t"])
        return out

    # -------------------------------------------------------------- render
    def length(self):
        return self.tbar(self.bar)

    def render_inst(self):
        spb, total = self.spb, self.length()
        drums, music, bass, fx = Bus(total), Bus(total), Bus(total), Bus(total)
        K, Sn, Cl, H, HO = kick(), snare(), clap(), hat(), hat(True)
        kicks = []
        for s in self.sections:
            for bi in range(s["bars"]):
                bar = s["start"] + bi
                t0 = self.tbar(bar)
                ch = s["chords"][bi]
                notes = self.chord(ch)
                last2 = bi >= s["bars"] - 2
                dr = s.get("drums", "none")
                if s.get("roll") and last2:
                    dr = "roll"
                if s.get("tick"):
                    for b in range(4):
                        drums.add(t0 + b * spb, tick(), 0.35, 0.4 if b % 2 else -0.4)
                if dr == "heart":
                    for b in (0, 2):
                        tb = t0 + b * spb
                        drums.add(tb, K, 0.7); drums.add(tb + spb * 0.28, K, 0.45)
                        kicks.append(tb)
                if dr == "kick" and bi >= s.get("drums_from", 0):
                    for b in range(4):
                        drums.add(t0 + b * spb, K, 0.9)
                        kicks.append(t0 + b * spb)
                elif dr in ("groove", "drop", "half"):
                    for b in range(4):
                        tb = t0 + b * spb
                        if dr == "half":
                            if b == 0:
                                drums.add(tb, K, 0.9); kicks.append(tb)
                            if b == 2:
                                drums.add(tb, Sn, 0.5, 0.05)
                        else:
                            drums.add(tb, K, 1.0); kicks.append(tb)
                            if dr == "groove" and b == 1 and bi % 2 == 1:
                                drums.add(tb + spb * 0.5, K, 0.6)
                            if b % 2 == 1:
                                drums.add(tb, Sn, 0.55, 0.05)
                                if dr == "drop":
                                    drums.add(tb, Cl, 0.45, -0.1)
                        for e in range(2 if dr != "drop" else 4):
                            sub = spb / (2 if dr != "drop" else 4)
                            open_ = dr == "drop" and e == 2
                            drums.add(tb + e * sub, HO if open_ else H, 0.22 if e % 2 == 0 else 0.14, 0.3)
                elif dr == "roll":
                    # snare roll speeding up across the last two bars
                    for b in range(4):
                        tb = t0 + b * spb
                        div = 2 if bi == s["bars"] - 2 and b < 2 else (4 if bi == s["bars"] - 2 or b < 2 else 8)
                        for k in range(div):
                            prog = ((bi - (s["bars"] - 2)) * 4 + b + k / div) / 8
                            drums.add(tb + k * spb / div, Sn, 0.2 + 0.45 * prog, 0.05)
                        drums.add(tb, K, 0.8); kicks.append(tb)
                if s.get("drone"):
                    music.add(t0, drone(notes, 4 * spb + 0.8), 0.6)
                # pads
                if s.get("pad", True):
                    music.add(t0, pad(notes, 4 * spb + 0.3), 0.55)
                # bass
                bs = s.get("bass")
                broot = self.bass_root(ch)
                if bs == "pluck":
                    for e in range(8):
                        if e in (0, 3, 4, 6) or s["intensity"] >= 1 and e in (7,):
                            bass.add(t0 + e * spb / 2, pluck_bass(broot + (12 if e == 7 else 0), spb / 2 * 0.95), 0.8)
                elif bs == "drive":
                    for e in range(8):
                        bass.add(t0 + e * spb / 2, drive_bass(broot + (12 if e % 2 else 0), spb / 2 * 0.9), 0.6)
                elif bs == "wobble":
                    pattern = [(0, 1.5, 2), (1.5, 0.5, 4), (2, 1, 1), (3, 1, 4)] if bi % 2 == 0 else [(0, 1, 2), (1, 1, 4), (2, 0.5, 8), (2.5, 0.5, 8), (3, 1, 2)]
                    for st, ln, rate in pattern:
                        bass.add(t0 + st * spb, wobble_bass(broot, ln * spb * 0.97, rate / spb / 4), 0.55)
                elif bs == "long":
                    bass.add(t0, drive_bass(broot, 4 * spb), 0.45)
                # arp
                if s.get("arp") and bi >= s.get("arp_from", 0):
                    for k in range(16):
                        m = notes[k % 3] + 12 * (1 + (k // 3) % 2)
                        music.add(t0 + k * spb / 4, arp_note(m, spb / 4 * 0.9), 0.12, 0.5 if k % 2 else -0.5)
                # stabs on offbeats
                if s.get("stabs"):
                    for b in range(4):
                        music.add(t0 + b * spb + spb / 2, stab([x + 12 for x in notes], spb * 0.4), 0.5, 0.2 if b % 2 else -0.2)
                # e-piano broken chords
                if s.get("keys"):
                    for k, (st, idx) in enumerate([(0, 0), (1, 1), (1.5, 2), (2, 1), (3, 2), (3.5, 0)]):
                        music.add(t0 + st * spb, keys(notes[idx] + 12, spb * 1.5), 0.3, -0.3 + 0.12 * k)
                    bass.add(t0, keys(broot + 12, 4 * spb), 0.35)
            # bell hook
            if s.get("hook"):
                hb, motif = s["hook"]
                for slot, ln, d in motif:
                    m = self.deg(d) + 12 + (s.get("hook_detune", 0) * (_rng.random() - 0.5))
                    music.add(self.tbar(s["start"] + hb) + slot * spb / 4, bell(m, ln * spb / 4 + 0.4), 0.22, 0.15)
            if s.get("impact"):
                fx.add(self.tbar(s["start"]), crash(), 0.35)
                fx.add(self.tbar(s["start"]), boom(), 0.7)
            for ev in s.get("sfx", []):
                bo, beat, kind = ev[:3]
                pan = ev[3] if len(ev) > 3 else 0
                fx.add(self.tbar(s["start"] + bo) + beat * spb, SFX[kind](), 0.9, pan)
            if s.get("riser"):
                bars = s["riser"]
                fx.add(self.tbar(s["start"] + s["bars"] - bars), riser(self.tbar(bars)), 0.35)
        # sidechain pump on music + bass
        g = np.ones(len(music.x))
        for tk in kicks:
            i = int(tk * SR)
            n = min(len(g) - i, int(spb * SR))
            if n > 0:
                g[i:i + n] = np.minimum(g[i:i + n], 1 - 0.55 * np.exp(-np.arange(n) / SR / 0.09))
        if self.dist:
            drums.x = np.tanh(drums.x * 2.2) * 0.7
        if getattr(self, "want_stems", False):
            # same processing, kept apart so FL Studio gets one file per group
            gm = g[:, None]
            self.stems = {
                "Drums": reverb(drums.x, 1.8, 0.12),
                "Bass": reverb(bass.x * gm, 1.8, 0.12),
                "Music": reverb(music.x * gm, 1.8, 0.12) + reverb(music.x * gm, 2.4, 0.18) * 0.5,
                "Noises and FX": reverb(fx.x, 3.0, 0.5),
            }
            for x in self.stems.values():
                self.post(x)
            return sum(self.stems.values())
        mix = drums.x + (music.x + bass.x) * g[:, None]
        mix = reverb(mix, 1.8, 0.12) + reverb(music.x * g[:, None], 2.4, 0.18) * 0.5
        mix += reverb(fx.x, 3.0, 0.5)        # noises echo through the house
        self.post(mix)
        return mix

    def post(self, x, voices=False):
        """Tape and glitch effects, applied the same way to inst and voices."""
        for s in self.sections:
            i0, i1 = int(self.tbar(s["start"]) * SR), int(self.tbar(s["start"] + s["bars"]) * SR)
            if s.get("warble"):
                warble(x, i0, i1, s["warble"])
            if s.get("crush"):
                crush(x, i0, i1)
            for bo in ([] if voices else s.get("stutter", [])):
                i = int((self.tbar(s["start"] + bo + 1) - self.spb) * SR)
                stutter(x, i, int(self.spb / 4 * SR), 4)
            if s.get("tapestop"):
                tape_stop(x, i1 - int(s["tapestop"] * SR), s["tapestop"])

    def render_voices(self, only=None):
        vb = Bus(self.length())
        for who, pan, gain in (("opp", -0.15, 0.55), ("bf", 0.15, 0.5)):
            if only and who != only:
                continue
            for i, n in enumerate(self.note_list(who)):
                vb.add(n["t"], voice(n["m"], n["len"] * 0.94, self.voices[who], i), gain, pan)
        x = reverb(vb.x, 1.6, 0.18)
        self.post(x, voices=True)
        return x


def save_ogg(x, path, peak=0.9):
    x = np.tanh(x / max(1e-9, np.abs(x).max()) * 1.2) / math.tanh(1.2) * peak
    data = (x * 32767).astype("<i2")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        w = os.path.join(tmp, "a.wav")
        with wave.open(w, "wb") as f:
            f.setnchannels(2)
            f.setsampwidth(2)
            f.setframerate(SR)
            f.writeframes(data.tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", w, "-c:a", "libvorbis", "-q:a", "5", path], check=True)


# ------------------------------------------------------------------ charts
def assign_lanes(notes, spb):
    """Arrows follow the melody: rising notes go up/right, falling go
    down/left, and no arrow lands on a lane still held by a hold note."""
    busy = [-1.0] * 4
    prev = None
    for n in notes:
        if prev is None or n["first"] or n["t"] - (prev["t"] + prev["len"]) > spb * 2:
            lane = (n["m"] // 2) % 4
        else:
            diff = n["m"] - prev["m"]
            pl = prev["lane"]
            if diff > 0:
                lane = 2 if pl != 2 else 3
                if diff > 4:
                    lane = 3 if pl != 3 else 2
            elif diff < 0:
                lane = 1 if pl != 1 else 0
                if diff < -4:
                    lane = 0 if pl != 0 else 1
            else:
                lane = pl if n["t"] - prev["t"] >= spb / 2 - 1e-6 else (pl + 2) % 4
        if busy[lane] > n["t"] - 0.02:
            free = [l for l in range(4) if busy[l] <= n["t"] - 0.02]
            if free:
                lane = min(free, key=lambda l: abs(l - lane))
        n["lane"] = lane
        hold = n["slots"] >= 3
        busy[lane] = n["t"] + (n["len"] if hold else 0.0)
        prev = n
    return notes


def chart_notes(notes, diff, spb):
    out = []
    for n in notes:
        slot = n["slot"]
        if diff == "easy" and slot % 4 != 0 and n["slots"] < 4:
            continue
        if diff == "normal" and slot % 2 != 0:
            continue
        min_hold = 4 if diff == "easy" else 3
        hold = (n["slots"] - 1) * spb / 4 * 1000 if n["slots"] >= min_hold else 0
        out.append({"time": round(n["t"] * 1000), "id": n["lane"], "sLen": round(hold), "type": 0})
    return out


def build_chart(song, diff, speed, char, stage):
    spb = song.spb
    opp = assign_lanes(song.note_list("opp"), spb)
    bf = assign_lanes(song.note_list("bf"), spb)
    events, last = [], None
    for ph in sorted(song.phrases, key=lambda p: p["bar"]):
        if ph["harmony"]:
            continue
        who = 0 if ph["who"] == "opp" else 1
        if any(p["harmony"] and p["bar"] == ph["bar"] for p in song.phrases):
            who = (ph["bar"] // 2) % 2   # duet: camera swaps every phrase
        t = round(song.tbar(ph["bar"]) * 1000)
        if who != last:
            events.append({"time": t, "name": "Camera Movement", "params": [who]})
            last = who
    events.insert(0, {"time": 0, "name": "Camera Movement", "params": [0]})
    return {
        "strumLines": [
            {"characters": [char], "type": 0, "position": "dad", "visible": True, "keyCount": 4,
             "notes": chart_notes(opp, diff, spb)},
            {"characters": ["bf"], "type": 1, "position": "boyfriend", "visible": True, "keyCount": 4,
             "notes": chart_notes(bf, diff, spb)},
            {"characters": ["gf"], "type": 2, "position": "girlfriend", "visible": False, "keyCount": 4, "notes": []},
        ],
        "events": events,
        "codenameChart": True,
        "chartVersion": "1.6.0",
        "scrollSpeed": speed,
        "stage": stage,
        "noteTypes": [],
    }
