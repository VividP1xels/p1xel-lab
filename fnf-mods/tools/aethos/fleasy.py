#!/usr/bin/env python3
"""The easy FL Studio Mobile kit: the song as five audio tracks that start together,
plus notes and sounds for the two voices. Run flmobile.py first.

Run:  python3 fnf-mods/tools/aethos/fleasy.py     Out: aethos-private/Test-Song-EASY.zip
"""
import os
import shutil
import subprocess
import tempfile
import zipfile

import numpy as np

import flmobile
import track as T

OUT = os.path.join(flmobile.PRIV, "fleasy")
DRUMS = ("kick", "snare", "hat", "open hat", "crash", "ride", "heart", "timpani")
BASS = ("reese", "sub", "growl")
README = """EASY KIT - 175 BPM

1. New project. Set the tempo to 175.
2. Add the 5 MP3 files, each on its own track, all starting at the very beginning.
3. Press play. That's the whole song! Save it.

Now you can cut, move, copy, mute or change the volume of each track.

WANT TO CHANGE THE NOTES THEY SING? (folder "Change the singing")
Mute the Jeffy track, add a DirectWave instrument, load Jeffy.dwp,
then import Jeffy.mid on it. Marvin works the same way.
"""


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    extra = os.path.join(OUT, "Change the singing")
    os.makedirs(extra)
    inst, stems, vox = T.render(T.make())
    # split the finished band so that the three parts add up to exactly what it was
    cut = {k: T.flt(v, "high", 26) for k, v in stems.items()}
    raw = sum(cut.values())
    gain = np.divide(inst, raw, out=np.zeros_like(inst), where=np.abs(raw) > 1e-7)
    groups = {"Drums": DRUMS, "Bass": BASS, "Music": [k for k in cut if k not in DRUMS + BASS]}
    tracks = {f"{i} {n}": sum(cut[k] for k in ks) * gain * T.INST for i, (n, ks) in enumerate(groups.items(), 1)}
    err = np.abs(sum(tracks.values()) - inst * T.INST).max()
    assert err < 1e-3, err
    tracks["4 Jeffy"], tracks["5 Marvin"] = np.tanh(vox["jeffy"]) * T.VOX, np.tanh(vox["marvin"]) * T.VOX
    top = max(np.abs(x).max() for x in tracks.values())
    with tempfile.TemporaryDirectory() as tmp:
        jobs = []
        for n, x in tracks.items():
            print(n, "peak %.2f" % (np.abs(x).max() / top * .95), "seconds %.1f" % (len(x) / T.SR))
            T.write_wav(os.path.join(tmp, n + ".wav"), x / top * .95)
            jobs.append(subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(tmp, n + ".wav"), "-b:a", "256k", os.path.join(OUT, n + ".mp3")]))
        assert not any(j.wait() for j in jobs)
    for n in ("01 Jeffy", "02 Marvin"):
        shutil.copy(os.path.join(flmobile.OUT, "Instruments", n + ".dwp"), os.path.join(extra, n[3:] + ".dwp"))
        shutil.copy(os.path.join(flmobile.OUT, "MIDI", n + ".mid"), os.path.join(extra, n[3:] + ".mid"))
    with open(os.path.join(OUT, "READ ME.txt"), "w") as f:
        f.write(README)
    z = os.path.join(flmobile.PRIV, "Test-Song-EASY.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as q:
        for base, _, fs in os.walk(OUT):
            for f in sorted(fs):
                q.write(os.path.join(base, f), os.path.relpath(os.path.join(base, f), OUT))
    print(z, os.path.getsize(z) // 1024, "KB")


if __name__ == "__main__":
    main()
