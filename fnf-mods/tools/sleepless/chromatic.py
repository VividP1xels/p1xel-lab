#!/usr/bin/env python3
"""Chromatic scales for Sleepless: BF and Shadow BF.

The voices come from voicebank.py: vowels from a real recorded voice
(MBROLA), re-sung at every pitch with the WORLD vocoder and shaped into
each character. See voicebank.py for how the two voices differ.

Each pack has:
  - "<Name> Chromatic.wav": the whole chromatic in one WAV for FL Studio's
    Slicex: every note in a row, the vowel moving on each note in a
    repeating order (CYCLE), with a gap and a slice marker at each note.
  - "Single notes": every note of every vowel as its own FLAC, with .sfz maps.
All audio is 48 kHz, 24-bit.

Run:  python3 fnf-mods/tools/sleepless/chromatic.py [shadow|bf]
Out:  fnf-mods/<Name>-Chromatic/, <Name>-Chromatic.zip and <Name>-Chromatic-Slicex.zip
"""
import os
import subprocess
import sys
import wave
import zipfile

import numpy as np

import voicebank

SR = voicebank.SR           # 48 kHz
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
LENGTH = 1.8                # seconds per sample

VOWELS = list(voicebank.PHONE)
DESCRIBE = {
    "ee": "eeee (see)", "ih": "ihhh (sit)", "eh": "ehhh (bed)", "aa": "aaaa (cat)", "ah": "ahhh (father)",
    "aw": "awww (saw)", "uh": "uhhh (cup)", "oh": "ohhh (go)", "oo": "oooo (moon)", "er": "errr (her)",
    "eye": "iiii (eye: ah into ee)", "ay": "ayyy (day: eh into ee)", "ow": "owww (now: ah into oo)",
    "oy": "oyyy (boy: aw into ee)",
}

PROFILES = {
    "shadow": dict(name="Shadow BF", folder="Shadow-BF-Chromatic", low=45, high=72),   # A2..C5
    "bf":     dict(name="BF", folder="BF-Chromatic", low=52, high=79),                 # E3..G5
}


def sing(midi, vowel, length=LENGTH, who="shadow", sr=SR):
    return voicebank.sing(midi, vowel, length, who, sr)


def save_wav(y, path, markers=None, sr=SR):
    """24-bit mono WAV. markers: [(sample, label)] written as cue points with
    labels, which FL Studio (Slicex, Edison) reads as slice markers."""
    import struct
    q = np.round(np.clip(y, -1, 1) * 8388607).astype("<i4")
    data = q.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    chunks = [b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, sr, sr * 3, 3, 24),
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


def save_flac(y, path):
    tmp = path[:-5] + ".tmp.wav"
    save_wav(y, tmp)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-c:a", "flac", "-sample_fmt", "s32",
                    "-bits_per_raw_sample", "24", path], check=True)
    os.remove(tmp)


def note_name(m):
    return f"{NOTE_NAMES[m % 12]}{m // 12 - 1}"


GAP = 0.25                  # silence between notes in the Slicex files


# the all-in-one chromatic: one note per semitone, the vowel moving on each note in this order
CYCLE = ["ee", "aa", "eye", "eh", "er", "oo", "oh", "ah", "ih", "aw", "uh", "ay", "ow", "oy"]


def build_vowel(job):
    who, vowel = job
    P = PROFILES[who]
    out = os.path.join(ROOT, P["folder"])
    folder = os.path.join(out, "Single notes", vowel)
    os.makedirs(folder, exist_ok=True)
    regions, full = [], []
    for m in range(P["low"], P["high"] + 1):
        name = f"{P['name']} {vowel} {m:03d} {note_name(m)}.flac"
        y = sing(m, vowel, who=who)
        save_flac(y, os.path.join(folder, name))
        full.append(y.astype(np.float32))
        lo = P["low"] - 6 if m == P["low"] else m
        hi = P["high"] + 6 if m == P["high"] else m
        regions.append(f"<region> sample={name} pitch_keycenter={m} lokey={lo} hikey={hi}")
    with open(os.path.join(folder, f"{P['name']} {vowel}.sfz"), "w", newline="\n") as f:
        f.write(f"// {P['name']} chromatic, vowel: " + DESCRIBE[vowel] + "\n<group> ampeg_release=0.15\n" + "\n".join(regions) + "\n")
    return vowel, full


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
{count} samples: {nv} vowels x {nn} notes ({lo} to {hi}), {length} seconds each.
Quality: 48 kHz, 24-bit, mono.
{about}

Vowels
{vowels}

"Single notes" has every note of every vowel as its own WAV, for samplers.
File names: "{name} <vowel> <MIDI number> <note>.flac", for example "{name} ah 060 C4.flac"
(FLAC is lossless, so it's the same quality as WAV at about half the size; FL opens it).
Note names use C4 = MIDI 60. FL Studio's piano roll calls that same key C5.

SLICEX (all in one file)
  "{name} Chromatic.wav" is the whole chromatic in ONE file: every note from {lo} up to
  {hi}, one after another, and the vowel changes on every note in a repeating order:
    {cycle}
  then it starts again from "ee". There's a short silence between notes.
  1. Add a Slicex channel (Channels > Add one > Slicex).
  2. Drag "{name} Chromatic.wav" onto Slicex. It cuts itself into {nn} slices, one per
     note (the file also has a slice marker at every note, named like "C4 ee").
  3. Slice 1 is on Slicex's first key, then one key per note, so playing up the
     keyboard plays the scale. Each slice keeps its own pitch.

OTHER SAMPLERS
  Quick way: drag one file (for example the C4 one) onto a Sampler channel. FL pitches it
  across the keyboard.
  Full chromatic: load a vowel's "Single notes" folder into DirectWave (or any sampler that reads .sfz,
  using the .sfz file in each folder) so every key plays its own recorded note.

Listen first: "{name} chromatic demo.ogg" plays a run on "ah" and then every vowel.
"""
CREDIT = """
Made from the MBROLA "us2" voice (a real recorded speaker) re-sung with the WORLD vocoder.
MBROLA voices may be used and shared for free but not sold: don't put these samples in
anything that's sold. The MBROLA licence is in LICENSE-MBROLA.txt.
"""
ABOUT = {
    "shadow": "Boyfriend's voice, but deeper: the same quick \"b\" on each note, a bigger, darker throat,\n"
              "a little rougher and breathier. Sung lower than BF.",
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
        for v, full in pool.imap_unordered(build_vowel, [(who, v) for v in VOWELS]):
            takes[v] = full
            print(who, "done", v)
    notes = list(range(P["low"], P["high"] + 1))
    seq = []
    for i, m in enumerate(notes):
        v = CYCLE[i % len(CYCLE)]
        seq.append((takes[v][i], f"{note_name(m)} {v}"))
    all_in_one(os.path.join(out, f"{P['name']} Chromatic.wav"), seq)
    demo(who)
    nn = P["high"] - P["low"] + 1
    shutil.copy("/usr/share/doc/mbrola-us2/copyright", os.path.join(out, "LICENSE-MBROLA.txt"))
    with open(os.path.join(out, "README.txt"), "w", newline="\n") as f:
        f.write(README.format(name=P["name"], count=len(VOWELS) * nn, nv=len(VOWELS), nn=nn,
                              lo=note_name(P["low"]), hi=note_name(P["high"]), length=LENGTH, about=ABOUT[who] + CREDIT, cycle=", ".join(CYCLE),
                              vowels="\n".join(f"  {k:4s} {DESCRIBE[k]}" for k in VOWELS)))
    # two zips (each stays under GitHub's 100 MB file limit): the samples, and the Slicex files
    one = lambda rel: rel.startswith(P["name"] + " Chromatic") and rel.endswith(".wav")
    for suffix, keep in (("", lambda rel: not one(rel)),
                         ("-Slicex", lambda rel: one(rel) or rel in ("README.txt", "LICENSE-MBROLA.txt"))):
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
