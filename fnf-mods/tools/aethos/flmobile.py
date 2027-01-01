#!/usr/bin/env python3
"""Editable kit of the song for FL Studio Mobile: a .dwp instrument (for its DirectWave)
and a MIDI file for every part, plus the band as audio. The app's own .flm project format
is not documented, so it can't be written from here.

Run:  python3 fnf-mods/tools/aethos/flmobile.py     Out: aethos-private/Test-Song-FL-Mobile.zip
"""
import os
import shutil
import struct
import subprocess
import zipfile

import numpy as np

import build
import dwp
import track as T

PRIV = os.path.dirname(T.VOICES)
OUT = os.path.join(PRIV, "flmobile")
# file name: the song parts inside it
KIT = {"03 Drums": ["kick", "snare", "hat", "open hat", "crash", "ride", "heart"], "04 Bass": ["reese"], "05 Low Sub": ["sub"], "06 Monster Bass": ["growl"], "07 Guitar": ["guitar"],
       "08 Church Organ": ["organ"], "09 Big Synth": ["saws"], "10 Choir": ["choir"], "11 Scary Strings": ["tremolo"], "12 Short Strings": ["staccato"], "13 Low Strings": ["low strings"],
       "14 Plucks": ["pizzicato"], "15 Piano": ["piano"], "16 Music Box": ["music box"], "17 Bell": ["tubular bell"], "18 War Drum": ["timpani"], "19 Hits": ["hit"], "20 Ghost Voice": ["theremin"]}
VOICES = {"01 Jeffy": ("opp", "jeffy"), "02 Marvin": ("bf", "marvin")}
KEYS = {"heart": 35}                                              # the heartbeat gets its own drum key
LOUD = .62                                                        # instruments against the untouched voice samples
NOTE = ("C", "Cs", "D", "Ds", "E", "F", "Fs", "G", "Gs", "A", "As", "B")


def chunk(t, d):
    return struct.pack("<IQ", t, len(d)) + d


def save_bank(path, name, template, notes):
    """notes: {key: int16 stereo, or None to keep that zone's own sound}, in the template's zones order."""
    b = open(template, "rb").read()
    top = list(dwp.chunks(b, 90, len(b)))
    zones = [d for t, d in top if t == 3]
    made = []
    for i, (key, x) in enumerate(notes):
        z, src = b"", zones[i % len(zones)]
        for t, d in dwp.chunks(src, 0, len(src)):
            label = f"{name}_{NOTE[key % 12]}{key // 12}"
            if t == 0x1f4:
                d = bytes([key, key, key]) + d[3:]
            elif t == 0x1f5:
                d = label.encode()
            elif t == 0x1f6:
                d = (label + ".wav").encode()
            elif t == 0x1f7 and x is not None:
                d = struct.pack("<IIIIfIIIII", len(x), 0, 2, 4, 44100., 0, 0, len(x) - 1, 0, 16)
            elif t == 0x205 and x is not None:
                d = bytes(128 * 4) + x.astype("<i2").tobytes() + bytes(384 * 4)
            z += chunk(t, d)
        made.append(chunk(3, z))
    body, done = b"", False
    for t, d in top:
        if t == 3:
            body += b"" if done else b"".join(made)
            done = True
            continue
        body += chunk(t, name.encode() if t == 0x66 else (name + ".dwp").encode() if t == 0x67 else d)
    head = bytearray(b[:90])
    struct.pack_into("<I", head, 40, 90 + len(body) - 48)
    struct.pack_into("<I", head, 74, len(made))
    with open(path, "wb") as f:
        f.write(bytes(head) + body)


def bank_of(job):
    """Records every key a part uses, one after the other, and slices the notes apart."""
    names, parts = job
    out = {}
    for n in names:
        longest = {}
        for _, ln, k, _ in parts[n]:
            longest[k] = max(longest.get(k, 0), ln)
        keys, gap = sorted(longest), 32
        seq = [(i * gap, longest[k], k, .9) for i, k in enumerate(keys)]
        x = T.stem((n, seq, int((len(keys) * gap + 4) * T.STEP * T.SR)))[1] * T.GAIN[n] * LOUD
        for i, k in enumerate(keys):
            a = int(i * gap * T.STEP * T.SR)
            tail = .9 if n in ("crash", "tubular bell", "music box") else .35
            y = x[a:a + int(min(gap * T.STEP - .02, longest[k] * T.STEP + tail) * T.SR)].copy()
            y[-2000:] *= np.linspace(1, 0, 2000)[:, None]
            out[KEYS.get(n, k)] = (np.tanh(y * .9) / np.tanh(.9) * .98 * 32767).clip(-32767, 32767).astype(np.int16)
    return names, out


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    for d in ("Instruments", "MIDI", "Audio"):
        os.makedirs(os.path.join(OUT, d))
    s = T.make()
    files = {k: next(os.path.join(T.VOICES, f) for f in os.listdir(T.VOICES) if f.endswith(v[0])) for k, v in T.BANKS.items()}
    every = {}
    for label, (who, name) in VOICES.items():
        # same samples, moved to the keys they really sound on
        up = T.BANKS[name][1]
        keys = [k - up for k in dwp.load(files[name])]
        save_bank(os.path.join(OUT, "Instruments", label + ".dwp"), label[3:], files[name], [(k, None) for k in keys])
        every[label] = [(n["t"] / T.STEP, n["len"] / T.STEP * .97, n["m"], .9) for n in s.note_list(who)]
    with T.Pool(4) as pool:
        render = pool.map_async(bank_of, [(v, s.parts) for v in KIT.values()], chunksize=1)
        banks = {tuple(k): v for k, v in render.get()}
    for label, names in KIT.items():
        b = banks[tuple(names)]
        save_bank(os.path.join(OUT, "Instruments", label + ".dwp"), label[3:], files["jeffy"], sorted(b.items()))
        every[label] = sorted((t, ln, KEYS.get(n, k), v) for n in names for t, ln, k, v in s.parts[n])
    for label, notes in every.items():
        T.midi_file({label: notes}, os.path.join(OUT, "MIDI", label + ".mid"))
    T.midi_file(every, os.path.join(OUT, "MIDI", "00 Everything.mid"))
    song = os.path.join(PRIV, "codename", "songs", build.SONG, "song")
    for a, b in (("Inst.ogg", "Band without voices"), ("Voices.ogg", "Both voices")):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(song, a), "-b:a", "256k", os.path.join(OUT, "Audio", b + ".mp3")], check=True)
    whole = os.path.join(OUT, "Audio", "Whole song.mp3")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(song, "Inst.ogg"), "-i", os.path.join(song, "Voices.ogg"), "-filter_complex",
                    "amix=inputs=2:normalize=0,alimiter=limit=0.95:level=false", "-b:a", "256k", whole], check=True)
    shutil.copy(whole, os.path.join(PRIV, "Test-Song-preview.mp3"))
    return every


README = """TEST SONG KIT FOR FL STUDIO MOBILE      speed: 175 BPM

The names match: "01 Jeffy.mid" is the notes, "01 Jeffy.dwp" is the sound.

1. Import this zip into FL Studio Mobile. That puts everything in your files.
2. Make a new project and set the tempo to 175.
3. Add a channel with the DirectWave instrument. In its preset list, pick 01 Jeffy.
4. With that channel selected, use Import MIDI Tracks and pick 01 Jeffy.mid.
   Make sure the notes start at the very beginning.
5. Do the same for 02 to 20. Then save: that is your own project to edit.

QUICK WAY: to change only the singing, do just 01 and 02, and put
"Band without voices.mp3" on an audio track, lined up with the start.

Whole song.mp3 is there so you can hear how it should sound.
The whooshes and the scream are only in the audio files, not in the MIDI.
Turn any channel up or down to taste, and add some reverb to the organ, choir and strings.

Voices: Jeffy by Carrmay, Marvin from the SML Movie Resurgence DWP pack.
"""


if __name__ == "__main__":
    main()
    with open(os.path.join(OUT, "READ ME.txt"), "w") as f:
        f.write(README)
    z = os.path.join(PRIV, "Test-Song-FL-Mobile.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as q:
        for base, _, fs in os.walk(OUT):
            for f in sorted(fs):
                q.write(os.path.join(base, f), os.path.relpath(os.path.join(base, f), OUT))
    print(z, os.path.getsize(z) // 1024, "KB")
