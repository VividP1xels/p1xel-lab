#!/usr/bin/env python3
"""The simple FL Studio Mobile version: one MIDI song that opens from the app's Songs list,
and ten instruments with the same names as its tracks. No audio tracks.

Run:  python3 fnf-mods/tools/aethos/flsong.py     Out: aethos-private/Test-Song-FL-SIMPLE.zip
"""
import os
import shutil
import zipfile

import numpy as np

import dwp
import flmobile as M
import track as T

OUT = os.path.join(M.PRIV, "flsong")
TOMS = {}                                                         # war drum pitches -> tom keys, filled in main()
# instrument: (General MIDI program for when no sound is loaded, {song part: how far its keys move})
BAND = {"Drums": ("drums", {"kick": 0, "snare": 0, "hat": 0, "open hat": 0, "crash": 0, "ride": 0, "heart": -1, "timpani": 0}),
        "Bass": (38, {"reese": 0, "growl": 24, "sub": -12}), "Guitar": (30, {"guitar": 0}), "Synth": (81, {"saws": 0, "theremin": 0}), "Organ": (19, {"organ": 0}),
        "Choir": (52, {"choir": 0}), "Strings": (48, {"staccato": 0, "tremolo": 0, "low strings": 0, "pizzicato": 0}), "Creepy Bells": (10, {"music box": 0, "piano": 0, "hit": 0, "tubular bell": -12})}
VOICES = {"1 Jeffy": ("opp", "jeffy", 53), "2 Marvin": ("bf", "marvin", 54)}


def clean(notes):
    """One sound per key at a time: cut a note short when the same key is hit again."""
    out, last = [], {}
    for t, ln, k, v in sorted(notes, key=lambda n: (n[0], n[2], -n[1])):
        p = last.get(k)
        if p is not None and abs(out[p][0] - t) < .05:
            continue
        if p is not None and out[p][0] + out[p][1] > t:
            out[p][1] = t - out[p][0] - .02
        last[k] = len(out)
        out.append([t, ln, k, v])
    return [tuple(n) for n in out]


def record(job):
    """A list of keys played on one sound, sliced into samples: {key: stereo float}."""
    name, longest = job
    keys, gap, out = sorted(longest), 40, {}
    x = T.stem((name, [(i * gap, longest[k], k, .9) for i, k in enumerate(keys)], int((len(keys) * gap + 4) * T.STEP * T.SR)))[1] * T.GAIN[name] * M.LOUD
    tail = .9 if name in ("crash", "tubular bell", "music box") else .35
    for i, k in enumerate(keys):
        a = int(i * gap * T.STEP * T.SR)
        y = x[a:a + int(min(gap * T.STEP - .02, longest[k] * T.STEP + tail) * T.SR)].copy()
        y[-2000:] *= np.linspace(1, 0, 2000)[:, None]
        out[k] = y
    return name, out


def sounds(part):
    """Which sounds play a part: strings share one (a bow plus a shiver), the piano line goes to the music box."""
    return ["staccato", "tremolo"] if part in ("staccato", "tremolo", "low strings", "pizzicato") else ["music box"] if part == "piano" else ["reese", "sub"] if part == "reese" else [part]


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    inst, mids = os.path.join(OUT, "My Instruments"), os.path.join(OUT, "My MIDI")
    os.makedirs(inst)
    os.makedirs(mids)
    s = T.make()
    TOMS.update(zip(sorted({n[2] for n in s.parts["timpani"]}), (41, 43, 45, 47)))
    key = lambda part, move, k: TOMS[k] if part == "timpani" else k + move
    deep = {(n[0], n[2]) for n in s.parts["reese"]}               # the sub already plays inside the bass sound here
    use = {p: [n for n in s.parts[p] if p != "sub" or (n[0], n[2]) not in deep] for _, ps in BAND.values() for p in ps}
    assert set(use) == set(s.parts)
    need = {}
    for p, notes in use.items():
        for snd in sounds(p):
            for _, ln, k, _ in notes:
                need.setdefault(snd, {})[k] = max(need.get(snd, {}).get(k, 0), ln if p != "pizzicato" else 2)
    with T.Pool(4) as pool:
        rec = dict(pool.imap_unordered(record, need.items(), chunksize=1))
    files = {k: next(os.path.join(T.VOICES, f) for f in os.listdir(T.VOICES) if f.endswith(v[0])) for k, v in T.BANKS.items()}
    song, programs = {}, {}
    for label, (who, name, gm) in VOICES.items():
        M.save_bank(os.path.join(inst, label + ".dwp"), label[2:], files[name], [(k - T.BANKS[name][1], None) for k in dwp.load(files[name])])
        song[label] = [(n["t"] / T.STEP, n["len"] / T.STEP * .97, n["m"], .9) for n in s.note_list(who)]
        programs[label] = gm
    for i, (title, (gm, ps)) in enumerate(BAND.items(), 3):
        label, bank, owner = f"{i} {title}", {}, {}
        for p, move in ps.items():
            for k in {n[2] for n in use[p]}:
                to, who = key(p, move, k), tuple(sounds(p))
                assert owner.setdefault(to, who) == who, (label, to, who, owner[to])
                xs = [rec[q][k] * (.6 if q == "tremolo" else 1) for q in who]
                y = np.zeros((max(map(len, xs)), 2))
                for x in xs:
                    y[:len(x)] += x
                bank[to] = (np.tanh(y * .9) / np.tanh(.9) * .98 * 32767).clip(-32767, 32767).astype(np.int16)
        M.save_bank(os.path.join(inst, label + ".dwp"), title, files["jeffy"], sorted(bank.items()))
        song[label] = clean([(t, ln, key(p, move, k), v) for p, move in ps.items() for t, ln, k, v in use[p]])
        programs[label] = gm
    T.midi_file(song, os.path.join(mids, "Test Song.mid"), programs)
    z = os.path.join(M.PRIV, "Test-Song-FL-SIMPLE.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as q:
        for base, _, fs in os.walk(OUT):
            for f in sorted(fs):
                q.write(os.path.join(base, f), os.path.relpath(os.path.join(base, f), OUT))
    print(z, os.path.getsize(z) // 1024, "KB")


if __name__ == "__main__":
    main()
