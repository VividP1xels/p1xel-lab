#!/usr/bin/env python3
"""Exports each Sleepless song for FL Studio: one multi-track MIDI file (every
instrument and both vocal lines, with tempo and section markers) plus audio
stems that add up to the finished song.

Run:  python3 fnf-mods/tools/sleepless/flexport.py
Out:  fnf-mods/fl-projects/<Song>/ and fnf-mods/Sleepless-FL-Projects.zip
"""
import os
import struct
import sys
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import music   # noqa: E402
import songs   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "fl-projects")
PPQ = 96

OPP_NAMES = {"tv": "The TV", "shadow": "Shadow", "doppel": "Distorted BF"}
# track name -> (MIDI channel, General MIDI program) so FL picks sensible defaults
TRACKS = {
    "Drums": (9, 0), "Bass": (1, 38), "Pad": (2, 89), "Drone": (3, 95), "Keys": (4, 4), "Arp": (5, 80),
    "Stabs": (6, 81), "Music box": (7, 10),
}
DRUM_NOTES = {"kick": 36, "snare": 38, "clap": 39, "hat": 42, "open hat": 46, "tick": 37, "crash": 49}


# ---------------------------------------------------------------- recording
class Tagged(np.ndarray):
    """An audio buffer that remembers which note made it."""


REC = []


def tag(sig, track, notes, dur):
    v = np.asarray(sig).view(Tagged)
    v.info = (track, [int(round(n)) for n in notes], dur)
    return v


def install_recorder():
    orig_add = music.Bus.add

    def add(self, t, sig, gain=1.0, pan=0.0):
        info = getattr(sig, "info", None)
        if info is not None:
            REC.append((info[0], t, info[2], info[1], gain))
        return orig_add(self, t, np.asarray(sig), gain, pan)
    music.Bus.add = add

    def wrap(name, track, notes_fn, dur_fn):
        fn = getattr(music, name)

        def w(*a, **k):
            return tag(fn(*a, **k), track(*a, **k) if callable(track) else track, notes_fn(*a, **k), dur_fn(*a, **k))
        setattr(music, name, w)

    short = lambda *a, **k: 0.06
    for name, key in (("kick", "kick"), ("snare", "snare"), ("clap", "clap"), ("tick", "tick"), ("crash", "crash")):
        wrap(name, "Drums", lambda *a, key=key, **k: [DRUM_NOTES[key]], short)
    wrap("hat", "Drums", lambda open_=False, **k: [DRUM_NOTES["open hat" if open_ else "hat"]], short)
    wrap("pad", "Pad", lambda notes, dur: notes, lambda notes, dur: dur - 0.3)
    wrap("drone", "Drone", lambda notes, dur: [notes[0] - 12, notes[0] - 5], lambda notes, dur: dur - 0.8)
    for name in ("pluck_bass", "drive_bass"):
        wrap(name, "Bass", lambda m, dur: [m], lambda m, dur: dur)
    wrap("wobble_bass", "Bass", lambda m, dur, rate: [m], lambda m, dur, rate: dur)
    wrap("arp_note", "Arp", lambda m, dur: [m], lambda m, dur: dur)
    wrap("stab", "Stabs", lambda notes, dur: notes, lambda notes, dur: dur)
    wrap("bell", "Music box", lambda m, dur: [m], lambda m, dur: max(0.05, dur - 0.4))
    # keys play both chords (Music bus) and the bass line under them
    wrap("keys", "Keys", lambda m, dur: [m], lambda m, dur: dur)


# ---------------------------------------------------------------- MIDI file
def vlq(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def meta(kind, data):
    return b"\xff" + bytes([kind]) + vlq(len(data)) + data


def track_chunk(events):
    """events: [(tick, order, bytes)] -> MTrk chunk."""
    events.sort(key=lambda e: (e[0], e[1]))
    body, last = b"", 0
    for tick, _, data in events:
        body += vlq(tick - last) + data
        last = tick
    body += vlq(0) + meta(0x2F, b"")
    return b"MTrk" + struct.pack(">I", len(body)) + body


def write_midi(song, path, vocal_notes):
    tick = lambda t: int(round(t / song.spb * PPQ))
    tempo = [(0, 0, meta(0x03, song.title.encode())),
             (0, 0, meta(0x51, struct.pack(">I", int(song.spb * 1e6))[1:])),
             (0, 0, meta(0x58, bytes([4, 2, 24, 8])))]
    for s in song.sections:
        tempo.append((tick(song.tbar(s["start"])), 1, meta(0x06, s["kind"].upper().encode())))
    chunks = [track_chunk(tempo)]

    by_track = {}
    for track, t, dur, notes, gain in REC:
        by_track.setdefault(track, []).append((t, dur, notes, gain))
    for name, notes in vocal_notes.items():
        by_track[name] = notes

    order = list(vocal_notes) + [n for n in TRACKS if n in by_track]
    for ch_i, name in enumerate(order):
        ch, prog = TRACKS.get(name, (10 + ch_i % 5 if ch_i % 5 != 0 else 11, 54))
        if name in vocal_notes:
            ch, prog = (12 + list(vocal_notes).index(name), 54)   # 54 = voice oohs
        notes = by_track[name]
        top = max(g for *_, g in notes) or 1
        ev = [(0, 0, meta(0x03, name.encode())), (0, 0, bytes([0xC0 | ch, prog]))]
        for t, dur, pitches, gain in notes:
            v = int(np.clip(45 + 82 * gain / top, 1, 127))
            a, b = tick(t), max(tick(t) + 1, tick(t + dur))
            for pnum in pitches:
                pnum = int(np.clip(pnum, 0, 127))
                ev.append((a, 2, bytes([0x90 | ch, pnum, v])))
                ev.append((b, 1, bytes([0x80 | ch, pnum, 0])))
        chunks.append(track_chunk(ev))
    with open(path, "wb") as f:
        f.write(b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), PPQ) + b"".join(chunks))
    return order


# ---------------------------------------------------------------- export
def export(make):
    REC.clear()
    s = make()
    s.want_stems = True
    folder = os.path.join(OUT, s.title.replace("'", ""))
    os.makedirs(os.path.join(folder, "stems"), exist_ok=True)
    print(f"exporting {s.title}...")
    inst = s.render_inst()
    opp_name = OPP_NAMES[s.voices["opp"]]
    vox = {f"Vocals - {opp_name}": s.render_voices("opp"), "Vocals - Boyfriend": s.render_voices("bf")}
    stems = dict(s.stems)
    stems.update(vox)
    # one shared gain so the stems still add up to the finished mix
    peak = np.abs(inst + sum(vox.values())).max()
    gain = 0.89 / max(1e-9, peak)
    for i, (name, x) in enumerate(stems.items()):
        save_ogg_linear(x * gain, os.path.join(folder, "stems", f"{i + 1} {name}.ogg"))

    shift = -12 if s.voices["opp"] == "shadow" else 0
    vocal_notes = {}
    for who, name in (("opp", f"Vocals - {opp_name}"), ("bf", "Vocals - Boyfriend")):
        vocal_notes[name] = [(n["t"], n["len"] * 0.94, [n["m"] + shift], 1.0) for n in s.note_list(who)]
    order = write_midi(s, os.path.join(folder, f"{s.title.replace(chr(39), '')}.mid"), vocal_notes)
    write_readme(s, folder, order, list(stems))
    return folder


def save_ogg_linear(x, path):
    """Like music.save_ogg but without normalizing or limiting, so stems sum correctly."""
    import subprocess
    import tempfile
    import wave
    data = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with tempfile.TemporaryDirectory() as tmp:
        w = os.path.join(tmp, "a.wav")
        with wave.open(w, "wb") as f:
            f.setnchannels(2)
            f.setsampwidth(2)
            f.setframerate(music.SR)
            f.writeframes(data.tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", w, "-c:a", "libvorbis", "-q:a", "6", path], check=True)


def write_readme(s, folder, tracks, stems):
    secs = "\n".join(f"  bar {x['start'] + 1:>3}  {x['kind']}" for x in s.sections)
    text = f"""{s.title}  -  {s.bpm} BPM, 4/4, {s.bar} bars ({int(s.length() // 60)}:{int(s.length() % 60):02d})

Open in FL Studio
  1. File > Import > MIDI file, and pick "{s.title.replace("'", "")}.mid".
     Tick "Start new project" so FL makes one channel per track at the right tempo.
     (Or drag the .mid onto an empty FL window.)
  2. Drag the files in "stems" onto the Playlist at bar 1. Played together they are
     the finished song, so you can mute a stem and replace it with your own sound.
  3. Save the project: that's your .flp.

MIDI tracks
{chr(10).join('  ' + t for t in tracks)}

Stems
{chr(10).join('  ' + t for t in stems)}

Sections (also saved as markers in the MIDI)
{secs}

The vocal tracks are the exact notes the game's arrows are charted from. If you change
the melody, re-chart the song in Codename Engine's chart editor.

The vocal stems are sung with the BF and Shadow BF chromatics (BF-Chromatic.zip and
Shadow-BF-Chromatic.zip, or the -Slicex zips for Slicex). To re-sing a melody, load a
chromatic onto the vocal MIDI track's channel (Slicex, DirectWave or Sampler).
Boyfriend's vowels go bah, beh, bee, bah, boh, bay... in order, note by note.
"""
    with open(os.path.join(folder, "README.txt"), "w", newline="\n") as f:
        f.write(text)


def main():
    install_recorder()
    folders = [export(m) for m in songs.SONGS]
    out = os.path.join(ROOT, "Sleepless-FL-Projects.zip")
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for folder in folders:
            for base, _, files in os.walk(folder):
                for fn in sorted(files):
                    full = os.path.join(base, fn)
                    z.write(full, os.path.join("Sleepless FL Projects", os.path.relpath(full, OUT)))
    print(f"zip: {out} ({os.path.getsize(out) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
