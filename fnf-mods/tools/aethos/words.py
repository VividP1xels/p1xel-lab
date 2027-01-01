"""Makes a chromatic (one held vowel per note) sing words.

The sound stays the character's own recording. A speech synthesizer (espeak-ng + mbrola)
only says how the mouth should move: its changing tone shape is pressed onto the recording,
and its breathy consonants (s, t, k...) are laid on top.
Needs: apt install espeak-ng mbrola-us2 mbrola-us3, pip install pyworld
"""
import subprocess
import tempfile

import numpy as np
import pyworld
from scipy.ndimage import gaussian_filter1d
from scipy.signal import resample_poly

SR = 44100
VOICE = {"opp": ("us2", 1.10), "bf": ("us3", 1.0)}               # mouth shapes: (mbrola voice, size; above 1 is a smaller head)
SOUNDS = {"voiles": "vahl"}                                     # say it the French way
NOISY = {"s", "S", "f", "T", "t", "k", "p", "tS", "h", "k_h", "t_h", "p_h", "z", "Z", "dZ"}
ONSETS = {"pl", "pr", "bl", "br", "tr", "dr", "kl", "kr", "gl", "gr", "fl", "fr", "sl", "sm", "sn", "sp", "st", "sk", "sw", "tw", "kw", "Tr", "Sr", "str", "spr", "skr", "vw", "hw"}

FLAT, SPAN, HISS, TONE = 1.0, 5.5, 1.5, 90                                  # how much of the held vowel to undo, range of the mouth, consonants


def vowel(p):
    return p[0] in "aeiouAEIOUV{@QO" and p not in ("_",) or p in ("r=", "I", "U")


def phonemes(text, voice):
    """Syllables of a line as [onset, vowel, coda], each a list of (sound, natural ms)."""
    say = " ".join(SOUNDS.get(w.strip(",.?!'"), w) for w in text.lower().replace("-", "").split())
    out = subprocess.run(["espeak-ng", "-v", {"us2": "us-mbrola-2", "us3": "us-mbrola-3"}[voice], "--pho", "-q", say], capture_output=True, text=True, check=True).stdout
    ph = []
    for ln in out.splitlines():
        f = ln.split()
        if len(f) < 2 or f[0] in ("_", ";"):
            continue
        if ph and ph[-1][0] == f[0] and vowel(f[0]):              # long vowels come in two halves
            continue
        ph.append((f[0], float(f[1])))
    at = [i for i, (p, _) in enumerate(ph) if vowel(p)]
    syl = []
    prev_end = 0
    for n, i in enumerate(at):
        cons = ph[prev_end:i]
        cut = 0
        if n and len(cons) > 1:
            name = [c[0].split("_")[0] for c in cons]
            cut = next((k for k in range(len(cons)) if len(cons) - k == 1 or "".join(name[k:]) in ONSETS), len(cons) - 1)
        if n:
            syl[-1][2] = cons[:cut]
        syl.append([cons[cut:], ph[i], []])
        prev_end = i + 1
    syl[-1][2] = ph[prev_end:]
    for q in syl:
        if "voiles" in text and [c[0] for c in q[0]][-1:] == ["v"] and q[1][0] in ("A", "O"):
            q[0].append(("w", 55.))
    return syl


def timeline(text, notes, voice):
    """notes: [(start s, length s)], one per syllable. Returns [(sound, start, length)]: each vowel lands on its note."""
    syl = phonemes(text, voice)
    assert len(syl) == len(notes), (text, len(syl), len(notes), ["".join(c[0] for c in s[0]) + s[1][0] + "".join(c[0] for c in s[2]) for s in syl])
    out = []
    for i, ((on, v, _), (t, ln)) in enumerate(zip(syl, notes)):
        before = syl[i - 1][2] if i else []
        cons = [(p, min(d, 75.) / 1000, 0) for p, d in before] + [(p, min(d, 80.) / 1000, 1) for p, d in on]
        room_ = .20 if not i else min(.45 * (t - notes[i - 1][0]), .20)
        total = sum(c[1] for c in cons)
        k = min(1, room_ / total) if total else 1
        gap = i and t - (notes[i - 1][0] + notes[i - 1][1]) > .12     # a rest: the last word closes before it
        if gap:
            tail = [c for c in cons if not c[2]]
            x = notes[i - 1][0] + notes[i - 1][1] - sum(c[1] for c in tail)
            out[-1][2] = x - out[-1][1]
            for p, d, _ in tail:
                out.append([p, x, d])
                x += d
            cons = [c for c in cons if c[2]]
            k = 1
        x = t - sum(c[1] for c in cons) * k
        if out and not gap:
            out[-1][2] = x - out[-1][1]
        elif out:
            out.append(["_", out[-1][1] + out[-1][2], x - out[-1][1] - out[-1][2]])
        for p, d, _ in cons:
            out.append([p, x, d * k])
            x += d * k
        out.append([v[0], t, ln])
    tail = [(p, min(d, 90.) / 1000) for p, d in syl[-1][2]]
    x = notes[-1][0] + max(notes[-1][1] - sum(d for _, d in tail), .06)
    out[-1][2] = x - out[-1][1]
    for p, d in tail:
        out.append([p, x, d])
        x += d
    return out


def speak(line, voice, hz=125):
    """Runs mbrola over a timeline: the plain voice at 44.1 kHz, starting at the first sound."""
    with tempfile.TemporaryDirectory() as d:
        t0, now, rows = line[0][1], 0, ["_ 60"]
        for p, t, ln in line:
            end = max(now + 12, round((t + ln - t0) * 1000))
            rows.append(f"{p} {end - now} 50 {hz}")
            now = end
        rows.append("_ 80")
        with open(d + "/a.pho", "w") as f:
            f.write("\n".join(rows) + "\n")
        subprocess.run(["mbrola", "-e", f"/usr/share/mbrola/{voice}/{voice}", d + "/a.pho", d + "/a.wav"], check=True, capture_output=True)
        import wave
        with wave.open(d + "/a.wav") as w:
            x, sr = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768, w.getframerate()
    x = resample_poly(x, 441, sr // 100)
    return x[int(.06 * SR):], t0


def press(carrier, line, who, depth=1.3, hop=256, size=2048):
    """carrier: the sung chromatic for this phrase, mono, starting at line[0]'s time. Returns it singing the words."""
    voice, head = VOICE[who]
    mod, _ = speak(line, voice)
    n = min(len(carrier), len(mod))
    mod, carrier = mod[:n], carrier[:n]
    f0, t = pyworld.harvest(mod.astype(np.float64), SR, f0_floor=70, f0_ceil=300, frame_period=1000 * hop / SR)
    env = np.log(np.sqrt(pyworld.cheaptrick(mod.astype(np.float64), f0, t, SR, fft_size=size)) + 1e-6)          # frames x bins
    bins = np.arange(size // 2 + 1)
    env = np.stack([np.interp(bins / head, bins, e) for e in env])
    top = int(7300 * size / SR * head)                            # the synthesizer stops at 8 kHz: hold its last band above
    env[:, top:] = env[:, top - 12:top].mean(1, keepdims=True)
    env = gaussian_filter1d(env, 1.0, axis=0)
    win = np.hanning(size + 1)[:-1]
    pad = np.pad(carrier, (size // 2, size))
    F = np.stack([np.fft.rfft(pad[i * hop:i * hop + size] * win) for i in range(n // hop + 1)])
    mag = np.log(np.abs(F) + 1e-6)
    own = gaussian_filter1d(mag, 14, axis=1)                      # the recording's own mouth shape...
    own_tone = gaussian_filter1d(mag, TONE, axis=1)                 # ...and its overall tone, which is kept
    m = min(len(env), len(F))
    env, F, own, own_tone = env[:m], F[:m], own[:m], own_tone[:m]
    loud = env[:, 8:330].mean(1)
    talk = loud > np.percentile(loud, 30)
    usual = gaussian_filter1d(env[talk].mean(0), 40)
    shape = (depth * (env - usual)).clip(-SPAN, SPAN * .55)
    G = np.exp(shape - FLAT * (own - own_tone))
    out = np.zeros(n + 2 * size)
    norm = np.zeros(n + 2 * size)
    for i in range(m):
        out[i * hop:i * hop + size] += np.fft.irfft(F[i] * G[i]) * win
        norm[i * hop:i * hop + size] += win ** 2
    y = (out / np.maximum(norm, .2))[size // 2:size // 2 + n]
    # keep the loudness of the recording, then add the consonants
    y *= np.sqrt((carrier ** 2).mean() / ((y ** 2).mean() + 1e-12))
    gate = np.zeros(n)
    for p, a, ln in line:
        if p in NOISY:
            i = int((a - line[0][1]) * SR)
            gate[max(i, 0):max(i + int(ln * SR), 0)] = 1
    gate = gaussian_filter1d(gate, 90)
    hiss = np.fft.irfft(np.fft.rfft(mod) * (np.fft.rfftfreq(n, 1 / SR) > 1200), n) * gate
    k = np.sqrt((carrier ** 2).mean()) / (np.sqrt((mod ** 2).mean()) + 1e-9)
    return y + hiss * k * HISS
