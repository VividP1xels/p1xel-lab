#!/usr/bin/env python3
"""Exports the song for FL Studio (project + sounds).

Run:  python3 fnf-mods/tools/aethos/flstudio.py [--project-only]
Out: aethos-private/Test-Song-FL-Studio.zip
"""
import os
import shutil
import subprocess
import sys
import zipfile

import numpy as np

import flp
import track as T

PRIV = os.path.dirname(T.VOICES)
OUT = os.path.join(PRIV, "flstudio")
NAMES = {"jeffy": "Jeffy", "marvin": "Marvin"}
GROUPS = {"Kick": ["kick", "heart"], "Snare": ["snare"], "Cymbals": ["hat", "open hat", "crash", "ride"], "Bass": ["reese", "sub", "growl"], "Guitar": ["guitar"],
          "Organ": ["organ"], "Synths": ["saws", "theremin"], "Piano": ["piano"], "Choir": ["choir"], "Strings": ["tremolo", "staccato", "low strings", "pizzicato"],
          "Bells": ["music box", "tubular bell"], "Hits": ["hit", "timpani"], "Effects": ["effects"]}
COLORS = [0x3A3AC8, 0x4A7AE0, 0x3FA9D8, 0x58B868, 0x7A5AC0, 0xC08A40, 0xB05898, 0x9A9A50, 0x60A0A0, 0x5060B0, 0x707070, 0x2020B0, 0x3070D0]


def oneshot(job):
    """One note of a part, recorded so that it plays at its own pitch on FL's C5 (key 60)."""
    name, notes = job
    if name in ("jeffy", "marvin"):
        smp = T.bank(name)[72]["x"].astype(np.float64)
        x = np.stack([np.interp(np.arange(0, len(smp) - 1, .5), np.arange(len(smp)), smp[:, c]) for c in (0, 1)], 1)
    else:
        key = 60 if name not in T.DRUMS else notes[0][2]
        x = T.stem((name, [(0, 12, key, .9)], int(2.2 * T.SR)))[1]
    return name, x / np.abs(x).max() * .8


def ogg(job):
    name, x = job
    wav = os.path.join(OUT, "Sounds", name + ".wav")
    T.write_wav(wav, x)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "7", wav[:-3] + "ogg"], check=True)
    os.remove(wav)


def main():
    again = "--project-only" in sys.argv                          # keep the sounds, rewrite the project and zips
    s = T.make()
    if not again:
        shutil.rmtree(OUT, ignore_errors=True)
        os.makedirs(os.path.join(OUT, "Sounds"))
        _, stems, vox = T.render(s)
        full = dict([(NAMES[k], v * T.VOX) for k, v in vox.items()] + [(g, sum(stems[k] for k in ks) * T.INST) for g, ks in GROUPS.items()])
    parts = {k: v for k, v in s.parts.items() if k != "heart"}
    parts["kick"] = sorted(parts["kick"] + s.parts["heart"])
    for who, name in (("opp", "jeffy"), ("bf", "marvin")):
        parts[name] = [(n["t"] / T.STEP, n["len"] / T.STEP, n["m"], .9) for n in s.note_list(who)]
    if not again:
        with T.Pool(4) as pool:
            shots = pool.map_async(oneshot, [(k, v) for k, v in parts.items()], chunksize=1)
            pool.map(ogg, [(k, v) for k, v in full.items()], chunksize=1)
            for k, x in shots.get():
                T.write_wav(os.path.join(OUT, "Sounds", f"one note - {k}.wav"), x)
    clips = [(k, f"Sounds\\{k}.ogg", COLORS[i % len(COLORS)]) for i, k in enumerate([*NAMES.values(), *GROUPS])]
    notes = []
    for i, (k, v) in enumerate(sorted(parts.items(), key=lambda q: q[0] not in NAMES)):
        if k in T.DRUMS:
            v = [(t, ln, 60, vel) for t, ln, _, vel in v]
        notes.append((NAMES.get(k, k.capitalize()), f"Sounds\\one note - {k}.wav", COLORS[i % len(COLORS)], v))
    marks = [(x["start"], x["kind"].replace("drop1", "first drop").replace("grin", "trade off")) for x in s.sections]
    secs = s.length() + 2.5
    flp.project(os.path.join(OUT, s.title + ".flp"), os.path.join(PRIV, "fl", "empty-20.8.flp"), os.path.join(PRIV, "fl", "full-20.8.flp"), s.title, T.BPM, clips, notes, marks, secs)
    T.midi_file(parts, os.path.join(OUT, s.title + ".mid"))
    os.makedirs(os.path.join(OUT, "Chromatics"), exist_ok=True)
    for name, label in (("jeffy", "Jeffy"), ("marvin", "Marvin")):
        src = next(f for f in os.listdir(T.VOICES) if f.endswith(T.BANKS[name][0]))
        shutil.copy(os.path.join(T.VOICES, src), os.path.join(OUT, "Chromatics", src.split("-", 1)[1]))
    for tag, skip in (("FL-Studio", ()),):                         # FL Mobile's kit: flmobile.py
        z = os.path.join(PRIV, f"Test-Song-{tag}.zip")
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as q:
            for base, _, fs in os.walk(OUT):
                for f in sorted(fs):
                    if not any(k in f for k in skip):
                        q.write(os.path.join(base, f), os.path.relpath(os.path.join(base, f), OUT))
        print(z, os.path.getsize(z) // 1024, "KB")


if __name__ == "__main__":
    main()
