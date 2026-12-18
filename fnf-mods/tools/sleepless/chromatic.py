#!/usr/bin/env python3
"""Chromatic scales for Sleepless: Shadow BF and a Boyfriend-style voice.

The voice is a source-filter model: a vocal-fold pulse (with pitch wobble,
breath and a faint growl) through five vocal-tract resonances per vowel.
Each character is a PROFILE of settings for that model:
  shadow  larger throat (lower vowels), growl, breath and a whispered copy,
          pitch sags flat at the end of each note.
  bf      small bright throat, pressed tone, a quick "b" onset on every note
          (bah, bee, boh...), quick vibrato, no sag.
The songs (music.py) sing with sing() directly, so the game's vocals and
the sample packs are the same voices.

Each pack also has the whole chromatic in one WAV (every note in a row, a
gap and a slice marker at each) for FL Studio's Slicex, plus one with every
vowel.

Run:  python3 fnf-mods/tools/sleepless/chromatic.py [shadow|bf]
Out:  fnf-mods/<Name>-Chromatic/, <Name>-Chromatic.zip and <Name>-Chromatic-Slicex.zip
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

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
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

PROFILES = {
    "shadow": dict(name="Shadow BF", folder="Shadow-BF-Chromatic", low=45, high=72,      # A2..C5
                   throat=0.93, open_q=0.62, sub=0.12, shimmer=0.05, scoop=-0.8, scoop_t=0.045,
                   vib=(5.1, 0.32, 0.28), sag=-0.45, breath=0.35, whisper=0.55, lowpass=7500,
                   grit=1.4, onset=None),
    "bf":     dict(name="BF", folder="BF-Chromatic", low=52, high=79,                    # E3..G5
                   throat=1.12, open_q=0.48, sub=0.0, shimmer=0.03, scoop=-0.5, scoop_t=0.025,
                   vib=(5.9, 0.24, 0.2), sag=0.0, breath=0.12, whisper=0.1, lowpass=11000,
                   grit=1.8, onset="b"),
}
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


def sing(midi, vowel, length=LENGTH, who="shadow"):
    P = PROFILES[who]
    throat = P["throat"]
    n = int(length * FS)
    t = np.arange(n) / FS
    base = 440.0 * 2 ** ((midi - 69) / 12)
    # pitch curve: scoop in, delayed vibrato, tiny drift, (shadow) sag at the end
    semis = P["scoop"] * np.exp(-t / P["scoop_t"])
    rate, depth, delay = P["vib"]
    vib_rate = rate + 0.4 * _rng.random()
    semis += depth * np.sin(2 * np.pi * vib_rate * t + _rng.random() * 6) * np.clip((t - delay) / 0.35, 0, 1)
    semis += 0.06 * smooth_noise(n, 6, FS)
    sag_len = min(0.32, length * 0.3)
    semis += P["sag"] * np.clip((t - (length - sag_len)) / sag_len, 0, 1) ** 2
    f0 = base * 2 ** (semis / 12) * (1 + 0.004 * smooth_noise(n, 40, FS))
    src, flow = glottal(f0, open_q=P["open_q"], sub=P["sub"], shimmer=P["shimmer"])

    # vowel formant path (diphthongs glide from the first to the second vowel)
    path = VOWELS[vowel]
    tracks = np.empty((n, 5))
    for j, extra in enumerate((3300, 3850)):
        tracks[:, 3 + j] = extra * throat
    if len(path) == 1:
        tracks[:, :3] = np.array(path[0]) * throat
    else:
        g = np.clip((t - 0.35 * length) / (0.4 * length), 0, 1)
        g = g * g * (3 - 2 * g)
        tracks[:, :3] = (np.array(path[0])[None] * (1 - g[:, None]) + np.array(path[1])[None] * g[:, None]) * throat
    if P["onset"] == "b":
        # lips opening: every resonance starts low and springs up to the vowel
        k = np.exp(-t / 0.018)
        tracks[:, :3] *= (1 - 0.45 * k)[:, None]
    # singers lift the first resonance when the note is higher than it
    tracks[:, 0] = np.maximum(tracks[:, 0], f0 * 1.15)
    bws = np.array([80, 100, 140, 220, 300])

    # breath: noise pulsed with the vocal folds, plus a whispered copy of the vowel
    noise = sosfilt(butter(2, 1400, "highpass", fs=FS, output="sos"), _rng.standard_normal(n))
    excite = src + noise * (0.18 + 0.25 * flow) * P["breath"]
    voice = resonate(excite, tracks, bws)
    y = voice
    if P["whisper"]:
        whisper = resonate(_rng.standard_normal(n) * 0.25, tracks * 1.02, bws * 1.6)
        d = int(0.012 * FS)
        whisper = np.concatenate([np.zeros(d), whisper[:-d]])
        y = voice + whisper * P["whisper"]

    y = sosfilt(butter(2, P["lowpass"], fs=FS, output="sos"), y)
    rel = min(0.16, length * 0.3)
    att = 0.012 if P["onset"] else 0.03
    env = np.clip(t / att, 0, 1) * np.clip((length - t) / rel, 0, 1)
    if P["onset"] == "b":
        env *= 1 + 0.5 * np.exp(-t / 0.05)                   # a little punch on the "b"
    env *= 1 + 0.06 * np.sin(2 * np.pi * 0.7 * t)
    y = y * env
    y = np.tanh(y / (np.abs(y).max() + 1e-9) * P["grit"])   # a touch of grit
    y = resample_poly(y, 1, OS)
    # same loudness on every note, peaks under -1 dB
    a, b = int(min(0.1, length * 0.2) * SR), int(max(length * 0.8, length - 0.2) * SR)
    rms = np.sqrt(np.mean(y[a:max(b, a + 1)] ** 2))
    y *= 0.14 / (rms + 1e-9)
    peak = np.abs(y).max()
    if peak > 0.89:
        y *= 0.89 / peak
    return y


def save_wav(y, path, markers=None):
    """16-bit mono WAV. markers: [(sample, label)] written as cue points with
    labels, which FL Studio (Slicex, Edison) reads as slice markers."""
    import struct
    data = (np.clip(y, -1, 1) * 32767).astype("<i2").tobytes()
    chunks = [b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, SR, SR * 2, 2, 16),
              b"data" + struct.pack("<I", len(data)) + data + (b"\0" if len(data) % 2 else b"")]
    if markers:
        cue = struct.pack("<I", len(markers)) + b"".join(
            struct.pack("<II4sIII", i + 1, pos, b"data", 0, 0, pos) for i, (pos, _) in enumerate(markers))
        chunks.append(b"cue " + struct.pack("<I", len(cue)) + cue)
        adtl = b"adtl"
        for i, (_, label) in enumerate(markers):
            txt = label.encode() + b"\0"
            body = struct.pack("<I", i + 1) + txt
            adtl += b"labl" + struct.pack("<I", len(body)) + body + (b"\0" if len(body) % 2 else b"")
        chunks.append(b"LIST" + struct.pack("<I", len(adtl)) + adtl)
    body = b"WAVE" + b"".join(chunks)
    with open(path, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", len(body)) + body)


def note_name(m):
    return f"{NOTE_NAMES[m % 12]}{m // 12 - 1}"


GAP = 0.25                  # silence between notes in the Slicex files


MAIN_VOWEL = {"shadow": "ah", "bf": "ah"}
SHORT = 1.0                 # note length in the all-vowels file


def build_vowel(job):
    who, vowel = job
    P = PROFILES[who]
    out = os.path.join(ROOT, P["folder"])
    folder = os.path.join(out, "Single notes", vowel)
    os.makedirs(folder, exist_ok=True)
    regions, full, short = [], [], []
    for m in range(P["low"], P["high"] + 1):
        name = f"{P['name']} {vowel} {m:03d} {note_name(m)}.wav"
        y = sing(m, vowel, who=who)
        save_wav(y, os.path.join(folder, name))
        full.append(y.astype(np.float32))
        short.append(sing(m, vowel, SHORT, who).astype(np.float32))
        lo = P["low"] - 6 if m == P["low"] else m
        hi = P["high"] + 6 if m == P["high"] else m
        regions.append(f"<region> sample={name} pitch_keycenter={m} lokey={lo} hikey={hi}")
    with open(os.path.join(folder, f"{P['name']} {vowel}.sfz"), "w", newline="\n") as f:
        f.write(f"// {P['name']} chromatic, vowel: " + DESCRIBE[vowel] + "\n<group> ampeg_release=0.15\n" + "\n".join(regions) + "\n")
    return vowel, full, short


def all_in_one(path, takes):
    """takes: [(audio, label)] -> one WAV, silence between takes, a slice marker on each."""
    gap = np.zeros(int(GAP * SR), np.float32)
    row, markers, pos = [], [], 0
    for y, label in takes:
        markers.append((pos, label))
        row += [y, gap]
        pos += len(y) + len(gap)
    save_wav(np.concatenate(row), path, markers)


def demo(who):
    """A listen-through: a chromatic run on 'ah', then a phrase across the vowels."""
    P = PROFILES[who]
    out = os.path.join(ROOT, P["folder"])
    up = 0 if who == "shadow" else 7
    parts = []
    gap = np.zeros(int(0.05 * SR))
    for m in range(57 + up, 70 + up):
        parts += [sing(m, "ah", 0.32, who)[: int(0.3 * SR)], gap]
    parts.append(np.zeros(int(0.4 * SR)))
    phrase = [(60, "ee"), (62, "ih"), (63, "eh"), (65, "aa"), (67, "ah"), (65, "aw"), (63, "uh"), (62, "oh"), (60, "oo"),
              (58, "er"), (60, "eye"), (63, "ay"), (62, "ow"), (60, "oy")]
    for m, v in phrase:
        parts += [sing(m + up, v, 0.9, who), gap]
    y = np.concatenate(parts)
    tmp = os.path.join(out, "_demo.wav")
    save_wav(y * 0.9, tmp)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-c:a", "libvorbis", "-q:a", "6",
                    os.path.join(out, f"{P['name']} chromatic demo.ogg")], check=True)
    os.remove(tmp)


README = """{name} CHROMATIC
{count} samples: {nv} vowels x {nn} notes ({lo} to {hi}), {length} seconds each, 44.1 kHz mono WAV.
{about}

Vowels
{vowels}

"Single notes" has every note of every vowel as its own WAV, for samplers.
File names: "{name} <vowel> <MIDI number> <note>.wav", for example "{name} ah 060 C4.wav".
Note names use C4 = MIDI 60. FL Studio's piano roll calls that same key C5.

SLICEX (all in one file)
  "{name} Chromatic.wav" is the whole chromatic in ONE file: every note from {lo} up to
  {hi} on "{mv}", one after another, with a short silence between notes.
  1. Add a Slicex channel (Channels > Add one > Slicex).
  2. Drag "{name} Chromatic.wav" onto Slicex. It cuts itself into {nn} slices, one per
     note (the file also has a slice marker at every note, which Slicex reads).
  3. Slice 1 is on Slicex's first key, then one key per note, so playing up the
     keyboard plays the scale. Each slice keeps its own pitch.

  "{name} Chromatic (all vowels).wav" is the same idea with every vowel: all {nn} notes
  on "ee", then all {nn} on "ih", and so on ({count} slices, 1 second each). Slicex can
  only put about 128 slices on the keyboard at once, so use the main file for singing
  and this one to pick vowels from (drag a slice out, or trim the file in Edison).

OTHER SAMPLERS
  Quick way: drag one file (for example the C4 one) onto a Sampler channel. FL pitches it
  across the keyboard.
  Full chromatic: load a vowel's "Single notes" folder into DirectWave (or any sampler that reads .sfz,
  using the .sfz file in each folder) so every key plays its own recorded note.

Listen first: "{name} chromatic demo.ogg" plays a run on "ah" and then every vowel.
"""
ABOUT = {
    "shadow": "A low, breathy, slightly growly voice with a whisper under it. Notes sag flat as they end.",
    "bf": "A bright Boyfriend-style voice. Every note starts with a quick \"b\" (bah, bee, boh...).\n"
          "It's an original voice made for this mod, not samples from the game.",
}


def build(who):
    import shutil
    from multiprocessing import Pool
    P = PROFILES[who]
    out = os.path.join(ROOT, P["folder"])
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    takes = {}
    with Pool() as pool:
        for v, full, short in pool.imap_unordered(build_vowel, [(who, v) for v in VOWELS]):
            takes[v] = (full, short)
            print(who, "done", v)
    notes = list(range(P["low"], P["high"] + 1))
    mv = MAIN_VOWEL[who]
    all_in_one(os.path.join(out, f"{P['name']} Chromatic.wav"),
               [(y, note_name(m)) for m, y in zip(notes, takes[mv][0])])
    all_in_one(os.path.join(out, f"{P['name']} Chromatic (all vowels).wav"),
               [(y, f"{v} {note_name(m)}") for v in VOWELS for m, y in zip(notes, takes[v][1])])
    demo(who)
    nn = P["high"] - P["low"] + 1
    with open(os.path.join(out, "README.txt"), "w", newline="\n") as f:
        f.write(README.format(name=P["name"], count=len(VOWELS) * nn, nv=len(VOWELS), nn=nn,
                              lo=note_name(P["low"]), hi=note_name(P["high"]), length=LENGTH, about=ABOUT[who], mv=MAIN_VOWEL[who],
                              vowels="\n".join(f"  {k:4s} {DESCRIBE[k]}" for k in VOWELS)))
    # two zips (each stays under GitHub's 100 MB file limit): the samples, and the Slicex files
    one = lambda rel: rel.startswith(P["name"] + " Chromatic") and rel.endswith(".wav")
    for suffix, keep in (("", lambda rel: not one(rel)),
                         ("-Slicex", lambda rel: one(rel) or rel == "README.txt")):
        z_out = os.path.join(ROOT, P["folder"] + suffix + ".zip")
        if os.path.exists(z_out):
            os.remove(z_out)
        with zipfile.ZipFile(z_out, "w", zipfile.ZIP_DEFLATED) as z:
            for base, _, files in os.walk(out):
                for fn in sorted(files):
                    full = os.path.join(base, fn)
                    rel = os.path.relpath(full, out)
                    if keep(rel):
                        z.write(full, os.path.join(P["name"] + " Chromatic", rel))
        print(f"zip: {z_out} ({os.path.getsize(z_out) / 1e6:.1f} MB)")


def main():
    for who in (sys.argv[1:] or list(PROFILES)):
        build(who)


if __name__ == "__main__":
    sys.exit(main())
