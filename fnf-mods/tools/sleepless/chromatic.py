#!/usr/bin/env python3
"""Shadow BF chromatic: long sung vowels on every semitone, for FL Studio.

The voice is a source-filter model: a vocal-fold pulse (with pitch wobble,
breath and a faint growl) through five vocal-tract resonances per vowel.
The shadow's throat is a little larger than a cartoon singer's, so the
vowels sit lower, and a whispered copy of each note sits under it.

Run:  python3 fnf-mods/tools/sleepless/chromatic.py
Out:  fnf-mods/Shadow-BF-Chromatic/ and fnf-mods/Shadow-BF-Chromatic.zip
"""
import os
import subprocess
import sys
import wave
import zipfile

import numpy as np
from scipy.signal import butter, lfilter, resample_poly, sosfilt

SR = 44100
OS = 2                      # synthesize at 2x and downsample (no aliasing)
FS = SR * OS
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "Shadow-BF-Chromatic")

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
LOW, HIGH = 45, 72          # A2 .. C5
LENGTH = 1.8                # seconds per sample

# formants (Hz) for an adult voice; bandwidths are set below
V = {
    "ee": (270, 2290, 3010), "ih": (390, 1990, 2550), "eh": (530, 1840, 2480), "aa": (660, 1720, 2410),
    "ah": (730, 1090, 2440), "aw": (570, 840, 2410), "uh": (640, 1190, 2390), "oh": (450, 830, 2380),
    "oo": (300, 870, 2240), "er": (490, 1350, 1690),
}
VOWELS = {k: [v] for k, v in V.items()}
VOWELS.update({"eye": [V["ah"], V["ee"]], "ay": [V["eh"], V["ee"]], "ow": [V["ah"], V["oo"]], "oy": [V["aw"], V["ee"]]})
DESCRIBE = {
    "ee": "eeee (see)", "ih": "ihhh (sit)", "eh": "ehhh (bed)", "aa": "aaaa (cat)", "ah": "ahhh (father)",
    "aw": "awww (saw)", "uh": "uhhh (cup)", "oh": "ohhh (go)", "oo": "oooo (moon)", "er": "errr (her)",
    "eye": "iiii (eye: ah into ee)", "ay": "ayyy (day: eh into ee)", "ow": "owww (now: ah into oo)",
    "oy": "oyyy (boy: aw into ee)",
}

THROAT = 0.93               # < 1: the shadow's vowels sit lower than a normal voice
_rng = np.random.default_rng(13)


def smooth_noise(n, cutoff, fs):
    sos = butter(2, cutoff, fs=fs, output="sos")
    x = sosfilt(sos, _rng.standard_normal(n))
    return x / (np.abs(x).max() + 1e-9)


def glottal(f0, open_q=0.62, speed=2.6, sub=0.12, shimmer=0.05):
    """Vocal-fold flow derivative (Rosenberg-style pulse) following the pitch curve f0."""
    phase = np.cumsum(f0) / FS
    frac = phase % 1.0
    k = np.floor(phase).astype(int)
    tp = open_q * speed / (1 + speed)          # opening part of the cycle
    tn = open_q - tp                           # closing part
    flow = np.where(frac < tp, 0.5 * (1 - np.cos(np.pi * frac / tp)),
                    np.where(frac < open_q, np.cos(np.pi * (frac - tp) / (2 * tn)), 0.0))
    amp = 1 + shimmer * _rng.standard_normal(k.max() + 2)[k]
    amp *= 1 - sub * (k % 2)                   # every other pulse weaker: a low growl
    d = np.diff(flow * amp, prepend=0) * FS / 400
    return d, flow


def resonate(x, tracks, bws):
    """Cascade of 2-pole resonators whose frequencies follow tracks (n x 5)."""
    block = 256
    y = x
    for i in range(tracks.shape[1]):
        out = np.empty_like(y)
        zi = np.zeros(2)
        for s in range(0, len(y), block):
            f = tracks[min(s + block // 2, len(y) - 1), i]
            r = np.exp(-np.pi * bws[i] / FS)
            a1, a2 = -2 * r * np.cos(2 * np.pi * f / FS), r * r
            b0 = 1 + a1 + a2
            out[s:s + block], zi = lfilter([b0], [1, a1, a2], y[s:s + block], zi=zi)
        y = out
    return y


def sing(midi, vowel, length=LENGTH, seed=0):
    n = int(length * FS)
    t = np.arange(n) / FS
    base = 440.0 * 2 ** ((midi - 69) / 12)
    # pitch curve: scoop in, delayed vibrato, tiny drift, sag at the end
    semis = -0.8 * np.exp(-t / 0.045)
    vib_rate = 5.1 + 0.4 * _rng.random()
    semis += 0.32 * np.sin(2 * np.pi * vib_rate * t + _rng.random() * 6) * np.clip((t - 0.28) / 0.35, 0, 1)
    semis += 0.06 * smooth_noise(n, 6, FS)
    semis += -0.45 * np.clip((t - (length - 0.32)) / 0.32, 0, 1) ** 2
    f0 = base * 2 ** (semis / 12) * (1 + 0.004 * smooth_noise(n, 40, FS))
    src, flow = glottal(f0)

    # vowel formant path (diphthongs glide from the first to the second vowel)
    path = VOWELS[vowel]
    tracks = np.empty((n, 5))
    for j, extra in enumerate((3300, 3850)):
        tracks[:, 3 + j] = extra * THROAT
    if len(path) == 1:
        tracks[:, :3] = np.array(path[0]) * THROAT
    else:
        g = np.clip((t - 0.35 * length) / (0.4 * length), 0, 1)
        g = g * g * (3 - 2 * g)
        tracks[:, :3] = (np.array(path[0])[None] * (1 - g[:, None]) + np.array(path[1])[None] * g[:, None]) * THROAT
    # singers lift the first resonance when the note is higher than it
    tracks[:, 0] = np.maximum(tracks[:, 0], f0 * 1.15)
    bws = np.array([80, 100, 140, 220, 300])

    # breath: noise pulsed with the vocal folds, plus a whispered copy of the vowel
    noise = sosfilt(butter(2, 1400, "highpass", fs=FS, output="sos"), _rng.standard_normal(n))
    excite = src + noise * (0.18 + 0.25 * flow) * 0.35
    voice = resonate(excite, tracks, bws)
    whisper = resonate(_rng.standard_normal(n) * 0.25, tracks * 1.02, bws * 1.6)
    d = int(0.012 * FS)
    whisper = np.concatenate([np.zeros(d), whisper[:-d]])
    y = voice + whisper * 0.55

    y = sosfilt(butter(2, 7500, fs=FS, output="sos"), y)     # dark top end
    env = np.clip(t / 0.03, 0, 1) * np.clip((length - t) / 0.16, 0, 1)
    env *= 1 + 0.06 * np.sin(2 * np.pi * 0.7 * t)
    y = y * env
    y = np.tanh(y / (np.abs(y).max() + 1e-9) * 1.4)          # a touch of grit
    y = resample_poly(y, 1, OS)
    # same loudness on every note, peaks under -1 dB
    rms = np.sqrt(np.mean(y[int(0.1 * SR):int((length - 0.2) * SR)] ** 2))
    y *= 0.14 / (rms + 1e-9)
    peak = np.abs(y).max()
    if peak > 0.89:
        y *= 0.89 / peak
    return y


def save_wav(y, path):
    data = (np.clip(y, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(data.tobytes())


def note_name(m):
    return f"{NOTE_NAMES[m % 12]}{m // 12 - 1}"


def build_vowel(vowel):
    folder = os.path.join(OUT, vowel)
    os.makedirs(folder, exist_ok=True)
    regions = []
    for m in range(LOW, HIGH + 1):
        name = f"Shadow BF {vowel} {m:03d} {note_name(m)}.wav"
        save_wav(sing(m, vowel), os.path.join(folder, name))
        lo = LOW - 6 if m == LOW else m
        hi = HIGH + 6 if m == HIGH else m
        regions.append(f"<region> sample={name} pitch_keycenter={m} lokey={lo} hikey={hi}")
    with open(os.path.join(folder, f"Shadow BF {vowel}.sfz"), "w", newline="\n") as f:
        f.write("// Shadow BF chromatic, vowel: " + DESCRIBE[vowel] + "\n<group> ampeg_release=0.15\n" + "\n".join(regions) + "\n")
    return vowel


def demo():
    """A listen-through: a chromatic run on 'ah', then a phrase across the vowels."""
    parts = []
    gap = np.zeros(int(0.05 * SR))
    for m in range(57, 70):
        parts += [sing(m, "ah", 0.32)[: int(0.3 * SR)], gap]
    parts.append(np.zeros(int(0.4 * SR)))
    phrase = [(60, "ee"), (62, "ih"), (63, "eh"), (65, "aa"), (67, "ah"), (65, "aw"), (63, "uh"), (62, "oh"), (60, "oo"),
              (58, "er"), (60, "eye"), (63, "ay"), (62, "ow"), (60, "oy")]
    for m, v in phrase:
        parts += [sing(m, v, 0.9), gap]
    y = np.concatenate(parts)
    tmp = os.path.join(OUT, "_demo.wav")
    save_wav(y * 0.9, tmp)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-c:a", "libvorbis", "-q:a", "6",
                    os.path.join(OUT, "Shadow BF chromatic demo.ogg")], check=True)
    os.remove(tmp)


README = """SHADOW BF CHROMATIC
{count} samples: {nv} vowels x {nn} notes ({lo} to {hi}), {length} seconds each, 44.1 kHz mono WAV.

Vowels
{vowels}

File names: "Shadow BF <vowel> <MIDI number> <note>.wav", for example "Shadow BF ah 060 C4.wav".
Note names use C4 = MIDI 60. FL Studio's piano roll calls that same key C5.

Using it in FL Studio
  Quick way: drag one file (for example the C4 one) onto a Sampler channel. FL pitches it
  across the keyboard. The nearer the note you play is to the sample's own note, the more
  natural it sounds.
  Full chromatic: load a vowel's folder into DirectWave (or any sampler that reads .sfz,
  using the .sfz file in each folder) so every key plays its own recorded note.
  Many FNF chromatic users instead put each vowel on its own channel and switch vowels per
  note in the piano roll.

Listen first: "Shadow BF chromatic demo.ogg" plays a run on "ah" and then every vowel.
"""


def main():
    import shutil
    from multiprocessing import Pool
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    with Pool() as pool:
        for v in pool.imap_unordered(build_vowel, list(VOWELS)):
            print("done", v)
    demo()
    with open(os.path.join(OUT, "README.txt"), "w", newline="\n") as f:
        f.write(README.format(count=len(VOWELS) * (HIGH - LOW + 1), nv=len(VOWELS), nn=HIGH - LOW + 1,
                              lo=note_name(LOW), hi=note_name(HIGH), length=LENGTH,
                              vowels="\n".join(f"  {k:4s} {DESCRIBE[k]}" for k in VOWELS)))
    out = os.path.join(ROOT, "Shadow-BF-Chromatic.zip")
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _, files in os.walk(OUT):
            for fn in sorted(files):
                full = os.path.join(base, fn)
                z.write(full, os.path.join("Shadow BF Chromatic", os.path.relpath(full, OUT)))
    print(f"zip: {out} ({os.path.getsize(out) / 1e6:.1f} MB)")


if __name__ == "__main__":
    sys.exit(main())
