"""Song one: an original fast horror track in E minor for Jeffy and Marvin.

Every part is a list of notes (time and length in 16ths, MIDI key, loudness), so the
same data makes the game audio, the arrows, the MIDI file and the FL Studio project.
Voices: the artists' DirectWave chromatics in aethos-private/voices (kept out of git).
Instruments: MuseScore_General soundfont (MIT licence) through fluidsynth, plus synths below.
"""
import os
import subprocess
import tempfile
import wave
from multiprocessing import Pool

import mido
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

import dwp
import music

SR, BPM = 44100, 175
STEP = 60 / BPM / 4                       # one 16th in seconds
INST, VOX = .60, .74                      # how loud the band and the voices are in every export
E = 64                                    # E4: 0 in the melodies below
SF = "/usr/share/sounds/sf3/MuseScore_General_Full.sf3"
VOICES = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "aethos-private", "voices")
# bank file, how far its keys sit above the note they sound
BANKS = {"jeffy": ("Carrmay_-_Jeffy.dwp", 12), "marvin": ("Marvin_No_FX.dwp", 1), "marvin_fx": ("-marvin.dwp", 12)}

# chords as semitones from E
Em, F, C, Am, B = (0, 3, 7), (1, 5, 8), (-4, 0, 3), (-7, -4, 0), (-5, -1, 2)

# melodies: (16th, length, semitones above E4), four bars each
A = [(0, 3, 0), (3, 3, 0), (6, 2, 7), (8, 2, 8), (10, 2, 7), (12, 4, 3), (16, 3, 8), (19, 3, 7), (22, 2, 5), (24, 6, 3), (30, 2, 5),
     (32, 3, 5), (35, 3, 5), (38, 2, 8), (40, 2, 12), (42, 2, 8), (44, 2, 7), (46, 2, 5), (48, 2, 7), (50, 2, 6), (52, 2, 7), (54, 2, 11), (56, 8, 7)]
A2 = [(0, 3, 12), (3, 3, 12), (6, 2, 11), (8, 2, 12), (10, 2, 7), (12, 4, 3), (16, 2, 8), (18, 2, 8), (20, 2, 7), (22, 2, 8), (24, 6, 12), (30, 2, 10),
      (32, 3, 8), (35, 3, 8), (38, 2, 7), (40, 2, 5), (42, 2, 7), (44, 4, 8), (48, 2, 11), (50, 2, 11), (52, 2, 7), (54, 2, 6), (56, 8, 7)]
A3 = [(0, 2, 0), (2, 1, 0), (3, 3, 3), (6, 2, 7), (8, 2, 8), (10, 2, 7), (12, 2, 3), (14, 2, 2), (16, 2, 3), (18, 1, 3), (19, 3, 7), (22, 2, 8), (24, 4, 12), (28, 4, 8),
      (32, 2, 5), (34, 1, 5), (35, 3, 8), (38, 2, 12), (40, 3, 13), (43, 3, 12), (46, 2, 8), (48, 2, 11), (50, 2, 7), (52, 2, 6), (54, 2, 2), (56, 8, -1)]
A4 = [(0, 2, 12), (2, 1, 12), (3, 3, 7), (6, 2, 12), (8, 2, 14), (10, 2, 15), (12, 4, 14), (16, 2, 12), (18, 1, 12), (19, 3, 8), (22, 2, 12), (24, 4, 15), (28, 4, 12),
      (32, 2, 8), (34, 1, 8), (35, 3, 5), (38, 2, 8), (40, 3, 12), (43, 3, 8), (46, 2, 7), (48, 2, 6), (50, 2, 7), (52, 2, 11), (54, 2, 14), (56, 8, 11)]
R = [(0, 1, 0), (1, 1, 3), (2, 1, 7), (3, 1, 8), (4, 2, 7), (6, 2, 3), (8, 1, 0), (9, 1, 3), (10, 1, 7), (11, 1, 12), (12, 4, 11),
     (16, 1, 8), (17, 1, 5), (18, 1, 1), (19, 1, 5), (20, 2, 8), (22, 2, 13), (24, 1, 12), (25, 1, 8), (26, 2, 5), (28, 4, 1),
     (32, 1, 3), (33, 1, 7), (34, 2, 8), (36, 2, 12), (38, 2, 15), (40, 2, 12), (42, 2, 8), (44, 2, 7), (46, 2, 3),
     (48, 1, 2), (49, 1, 6), (50, 2, 11), (52, 2, 7), (54, 2, 6), (56, 1, 7), (57, 1, 6), (58, 1, 3), (59, 1, 2), (60, 4, -1)]
R2 = [(0, 2, 12), (2, 1, 12), (3, 1, 11), (4, 2, 12), (6, 2, 7), (8, 1, 8), (9, 1, 7), (10, 2, 3), (12, 2, 0), (14, 2, 3),
      (16, 2, 13), (18, 1, 13), (19, 1, 12), (20, 2, 13), (22, 2, 8), (24, 1, 12), (25, 1, 8), (26, 2, 5), (28, 4, 8),
      (32, 2, 12), (34, 1, 15), (35, 1, 12), (36, 2, 8), (38, 2, 12), (40, 1, 7), (41, 1, 8), (42, 2, 12), (44, 2, 15), (46, 2, 14),
      (48, 2, 14), (50, 1, 11), (51, 1, 7), (52, 2, 6), (54, 2, 7), (56, 2, 11), (58, 2, 14), (60, 4, 11)]
D = [(0, 3, 12), (3, 3, 7), (6, 3, 12), (9, 3, 7), (12, 2, 15), (14, 2, 14), (16, 3, 13), (19, 3, 8), (22, 3, 13), (25, 3, 8), (28, 2, 17), (30, 2, 15),
     (32, 3, 12), (35, 3, 8), (38, 3, 12), (41, 3, 8), (44, 2, 15), (46, 2, 12), (48, 2, 11), (50, 2, 14), (52, 2, 11), (54, 2, 7), (56, 2, 6), (58, 2, 7), (60, 4, 11)]
D2 = [(0, 3, 7), (3, 3, 3), (6, 3, 7), (9, 3, 3), (12, 2, 12), (14, 2, 11), (16, 3, 8), (19, 3, 5), (22, 3, 8), (25, 3, 5), (28, 2, 13), (30, 2, 12),
      (32, 3, 8), (35, 3, 3), (38, 3, 8), (41, 3, 3), (44, 2, 12), (46, 2, 8), (48, 2, 7), (50, 2, 11), (52, 2, 7), (54, 2, 2), (56, 2, 3), (58, 2, 2), (60, 4, -1)]
Q = [(0, 8, 0), (8, 8, 7), (16, 12, 8), (28, 4, 7), (32, 8, 5), (40, 8, 3), (48, 14, 2)]
Q2 = [(0, 8, 12), (8, 8, 11), (16, 12, 8), (28, 4, 12), (32, 8, 7), (40, 8, 5), (48, 14, 6)]
SCALE = [0, 2, 3, 5, 7, 8, 11]


def bars(m, first, n=1):
    """n bars out of a melody, moved to start at 0."""
    return [(s - first * 16, l, d) for s, l, d in m if first * 16 <= s < (first + n) * 16]


def under(m):
    """The same line a third lower, for duets."""
    allowed = [o + s for o in (-12, 0, 12) for s in SCALE]
    return [(s, l, max(-3, [a for a in allowed if a <= d - 3][-1])) for s, l, d in m]


class Track(music.Song):
    """Arrangement plus parts. Notes in phrases are semitones above E4."""

    def __init__(self, title, folder):
        super().__init__(title, folder, BPM, 4, E, seed=7)
        self.parts = {}

    def deg(self, d):
        return self.vroot + d

    def add(self, part, t, length, key, vel=.8):
        self.parts.setdefault(part, []).append((t, length, key, vel))

    def chord_part(self, part, t, length, chord, octave=0, vel=.7):
        for c in chord:
            self.add(part, t, length, E + c + 12 * octave, vel)


def make(title="Test Song", folder="song-one"):
    s = Track(title, folder)
    prog_v, prog_d = [Em, C, Am, B], [Em, F, C, B]
    sec = {}
    for kind, n, prog in (("intro", 8, prog_v), ("verse", 16, prog_v), ("grin", 8, prog_d), ("drop1", 16, prog_d),
                          ("quiet", 12, prog_v), ("drop", 25, prog_d), ("outro", 5, prog_v)):
        sec[kind] = (s.bar, n)
        s.section(kind, n, prog, 1)
    at = {k: v[0] for k, v in sec.items()}
    # ---- voices
    v = at["verse"]
    for i, (who, m) in enumerate((("opp", A), ("bf", A2), ("opp", A3), ("bf", A4))):
        s.sing(who, m, v + 4 * i)
    g = at["grin"]
    for i in range(8):                                         # one bar each, faster and faster
        s.sing("opp" if i % 2 == 0 else "bf", bars(D if i % 4 < 2 else D2, i % 4), g + i)
    d = at["drop1"]
    for i, (who, m) in enumerate((("opp", R), ("bf", R2), ("opp", D), ("bf", R))):
        s.sing(who, m, d + 4 * i)
    q = at["quiet"]
    s.sing("opp", Q, q)
    s.sing("bf", Q2, q + 4)
    e = at["drop"]                                             # last 25 bars, the first beat of it lands after the scare
    for i, (who, m) in enumerate((("opp", R2), ("bf", D))):
        s.sing(who, m, e + 4 * i)
    for i, m in enumerate((R, D)):                             # both at once
        s.sing("bf", m, e + 8 + 4 * i)
        s.sing("opp", under(m), e + 8 + 4 * i, harmony=True)
    for i in range(4):                                         # trading half bars
        m = bars(R2 if i % 2 == 0 else R, i)
        s.sing("opp", [x for x in m if x[0] < 8], e + 16 + i)
        s.sing("bf", [x for x in m if x[0] >= 8], e + 16 + i)
    s.sing("opp", under(A4), e + 20, harmony=True)
    s.sing("bf", A4, e + 20)
    s.sing("bf", [(0, 12, 0)], e + 24)
    s.sing("opp", [(0, 12, 0)], e + 24, harmony=True)

    # ---- instruments
    rng = np.random.default_rng(5)
    for x in s.sections:
        kind, first = x["kind"], x["start"]
        heavy = kind in ("drop1", "drop")
        for i in range(x["bars"]):
            b, ch, root = (first + i) * 16, x["chords"][i], x["chords"][i][0]
            last, end = i == x["bars"] - 1, kind == "drop" and i == 24
            scare = kind == "quiet" and last
            if kind == "quiet" and i >= 8 and not last:        # build
                for k in range(16):
                    if k % (4 if i == 8 else 2 if i == 9 else 1) == 0:
                        s.add("snare", b + k, 1, 38, .3 + .06 * (i - 8) * 4 + k * .015)
                s.chord_part("strings", b, 16, ch, 1, .5 + .12 * (i - 8))
                for k in range(0, 16, 2):
                    s.add("bass", b + k, 1.6, E - 24 + root, .5 + .1 * (i - 8))
            if scare:
                continue
            if kind == "intro":
                s.chord_part("choir", b, 16, ch, 0, .35 + .03 * i)
                for st, ln, note in bars(A, i % 4):
                    s.add("music box", b + st, ln, E + 12 + note, .55)
                if i >= 4:
                    for k in range(0, 16, 2):
                        s.add("low strings", b + k, 1.2, E - 24 + (root if k % 8 < 6 else ch[2]), .55 + .03 * i)
                    for k in (0, 6, 12):
                        s.add("kick", b + k, 2, 36, .7)
                if last:
                    for k in range(8, 16):
                        s.add("snare", b + k, 1, 38, .35 + k * .035)
                continue
            if kind == "outro":
                s.chord_part("choir", b, 16, Em if last else ch, 0, .5 - .07 * i)
                for st, ln, note in bars(Q, i) if i < 4 else [(0, 16, 0)]:
                    s.add("music box", b + st, ln, E + 12 + note, .5)
                if i == 0:
                    s.add("tubular bell", b, 16, E - 12, .9)
                    s.add("crash", b, 8, 49, .8)
                continue
            if end:
                s.chord_part("orchestra hit", b, 4, (0, 3, 7), 0, 1)
                s.add("bass", b, 14, E - 24, 1)
                s.add("kick", b, 2, 36, 1)
                s.add("crash", b, 8, 49, 1)
                s.add("tubular bell", b, 16, E - 12, 1)
                continue
            if kind == "quiet":
                s.chord_part("choir", b, 16, ch, 0, .45)
                for k, n in enumerate((0, 2, 1, 2, 0, 2, 1, 2)):
                    s.add("piano", b + 2 * k, 2, E + 12 + ch[n], .38 + .06 * (k == 0))
                if i % 2 == 0 and i < 8:
                    s.add("tubular bell", b, 16, E - 12 + root, .55)
                    s.add("heart", b, 2, 36, .8)
                    s.add("heart", b + 3, 2, 36, .5)
                continue
            # ---- full band
            if i % 4 == 0:
                s.add("crash", b, 8, 49, .85)
            fill = i % 4 == 3
            ks = (0, 3, 10) if kind == "verse" else (0, 6, 10) if kind == "grin" else (0, 3, 6, 10, 11)
            for k in ks:
                s.add("kick", b + k, 1, 36, 1 if k in (0, 10) else .8)
            sn = [(4, 1), (12, 1)] + [(7, .28), (9, .32), (15, .3)] * (kind != "grin")
            if fill:
                sn += [(13, .6), (14, .75), (15, .95)] if heavy else [(14, .7), (15, .6)]
            for k, vel in sn:
                s.add("snare", b + k, 1, 38, vel)
            for k in range(0, 16, 1 if heavy else 2):
                s.add("hat", b + k, 1, 42, (.75 if k % 4 == 2 else .42) * (1 if k % 2 == 0 else .6) + float(rng.uniform(0, .08)))
            # bass: a pushing 3-3-2 figure
            for k, ln, o in ((0, 2.7, 0), (3, 2.7, 0), (6, 1.8, 12), (8, 1.8, 0), (10, 1.8, 0), (12, 1.8, 12), (14, 1.8, ch[2] - root)):
                s.add("bass", b + k, ln, E - 24 + root + (o if root + o < 13 else 0), .95 if k == 0 else .8)
            # piano ostinato, the thread through the song
            for k, n in enumerate((0, 1, 2, 1, 0, 1, 2, 1) if not heavy else (0, 2, 1, 2, 0, 2, 1, 2)):
                s.add("piano", b + 2 * k, 1.7, E + 12 + ch[n], .72 if k % 3 == 0 else .52)
            s.add("piano", b, 6, E - 12 + root, .8)
            s.add("piano", b + 6, 6, E - 12 + root, .7)
            if kind != "verse" or i >= 8:
                for k in (0, 3, 6, 8, 11, 14) if heavy else (0, 3, 6, 10, 12):
                    for n in (0, 7, 12):
                        s.add("guitar", b + k, 1.6 if k % 8 else 2.6, E - 24 + root + n, .85)
            if heavy:
                s.chord_part("choir", b, 16, ch, 1, .7)
                s.chord_part("strings", b, 16, ch, 1, .5)
                for k in range(16):
                    s.add("arp", b + k, .9, E + 12 + (ch + (ch[0] + 12,))[(k * 3) % 4], .55 if k % 4 else .75)
                if i % 2 == 0:
                    s.chord_part("orchestra hit", b, 3, ch, 0, .75)
                if i % 4 == 0:
                    s.add("tubular bell", b, 12, E - 12 + root, .7)
            elif i >= 4:
                s.chord_part("choir", b, 16, ch, 0, .5)
                for k in (0, 4, 8, 12) if kind == "grin" else (0, 8):
                    s.chord_part("strings", b + k, 1.5, ch, 0, .55)
    return s


# ------------------------------------------------------------------ sound
PROGRAMS = {"choir": 52, "strings": 48, "low strings": 43, "piano": 1, "music box": 10, "tubular bell": 14, "guitar": 30, "orchestra hit": 55}
DRUMS = {"kick": 36, "snare": 38, "hat": 42, "crash": 49, "heart": 36}
GAIN = {"choir": .30, "strings": .20, "low strings": .42, "piano": .46, "music box": .40, "tubular bell": .34, "guitar": .34, "orchestra hit": .34,
        "kick": .92, "snare": .60, "hat": .17, "crash": .30, "heart": .8, "bass": .52, "arp": .10}
DUCKED = {"bass": .75, "choir": .45, "strings": .45, "guitar": .5, "piano": .3, "arp": .5}


def flt(x, kind, f, order=2):
    return sosfilt(butter(order, f, btype=kind, fs=SR, output="sos"), x, axis=0)


def midi_file(parts, path):
    """One MIDI track per part; drums go on channel 10."""
    mf = mido.MidiFile(ticks_per_beat=96)
    head = mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(BPM), time=0)])
    mf.tracks.append(head)
    ch = 0
    for name, notes in parts.items():
        drum = name in DRUMS
        c = 9 if drum else ch
        if not drum:
            ch = ch + 1 if ch != 8 else 10
            ch = min(ch, 15)
        tr = mido.MidiTrack([mido.MetaMessage("track_name", name=name, time=0), mido.Message("program_change", channel=c, program=16 if drum else PROGRAMS.get(name, 81), time=0)])
        ev = []
        for t, ln, k, vel in notes:
            ev += [(round(t * 24), 1, k, vel), (max(round(t * 24) + 1, round((t + ln) * 24)), 0, k, 0)]
        now = 0
        for t, on, k, vel in sorted(ev, key=lambda x: (x[0], x[1])):
            tr.append(mido.Message("note_on" if on else "note_off", channel=c, note=int(k), velocity=int(np.clip(vel * 127, 1, 127)) if on else 0, time=t - now))
            now = t
        mf.tracks.append(tr)
    mf.save(path)


def read_wav(path):
    with wave.open(path) as w:
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2).astype(np.float64) / 32768


def soundfont(job):
    name, notes, total = job
    with tempfile.TemporaryDirectory() as d:
        midi_file({name: notes}, d + "/a.mid")
        subprocess.run(["fluidsynth", "-niq", "-R", "0", "-C", "0", "-g", "0.8", "-r", str(SR), "-F", d + "/a.wav", SF, d + "/a.mid"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        x = read_wav(d + "/a.wav")
    out = np.zeros((total, 2))
    out[:min(total, len(x))] = x[:total]
    return name, out


def synth(name, notes, total):
    out = np.zeros((total, 2))
    cache = {}
    rng = np.random.default_rng(1)
    for t, ln, k, vel in notes:
        key = (k, round(ln, 2)) if name in ("bass", "arp") else 0
        if key not in cache:
            if name == "kick":
                n = int(.26 * SR)
                x = np.arange(n) / SR
                y = np.tanh(2.6 * np.sin(2 * np.pi * np.cumsum(47 + 190 * np.exp(-x * 42)) / SR) * np.exp(-x * 11)) + .35 * rng.normal(size=n) * np.exp(-x * 400)
            elif name == "heart":
                n = int(.4 * SR)
                x = np.arange(n) / SR
                y = np.sin(2 * np.pi * np.cumsum(42 + 40 * np.exp(-x * 30)) / SR) * np.exp(-x * 12)
            elif name == "bass":
                n = int((ln * STEP + .02) * SR)
                x = np.arange(n) / SR
                f = 440 * 2 ** ((k - 69) / 12)
                saws = sum(2 * ((x * f * (1 + dt) + ph) % 1) - 1 for dt, ph in ((0, 0), (.006, .3), (-.006, .6))) / 3
                y = np.tanh(3.2 * (flt(saws, "low", 900) + .5 * flt(saws, "band", [900, 3200]) * np.exp(-x * 9)))
                y = .6 * flt(y, "low", 4200) + .75 * np.sin(2 * np.pi * f * x)
            else:                                               # arp
                n = int((ln * STEP + .05) * SR)
                x = np.arange(n) / SR
                f = 440 * 2 ** ((k - 69) / 12)
                y = np.where((x * f) % 1 < .25, 1., -1.) * np.exp(-x * 14)
            r = min(n, int(.008 * SR))
            y[-r:] *= np.linspace(1, 0, r)
            y[:44] *= np.linspace(0, 1, 44)
            cache[key] = y
        y = cache[key]
        i = int(t * STEP * SR)
        m = min(len(y), total - i)
        out[i:i + m] += y[:m, None] * vel
    if name == "arp":
        d = int(3 * STEP * SR)
        out[d:, 0] += .4 * out[:-d, 1]
        out[2 * d:, 1] += .3 * out[:-2 * d, 0]
    return name, out


def drum_layer(job):
    """Soundfont drums, tightened: snappier snare, crisper hats."""
    name, x = soundfont(job)
    if name == "snare":
        x = np.tanh(3.2 * (flt(x, "high", 140) + .5 * flt(x, "high", 2500)))
    if name == "hat":
        x = flt(x, "high", 5000)
    return name, x


def stem(job):
    name, notes, total = job
    if name in ("kick", "heart", "bass", "arp"):
        name, x = synth(name, notes, total)
    elif name in DRUMS:
        name, x = drum_layer(job)
    else:
        name, x = soundfont(job)
    if name == "guitar":
        x = flt(flt(np.tanh(5 * flt(x, "high", 120)), "low", 5200), "high", 110)
        x = np.stack([x[:, 0], np.roll(x[:, 1], 620)], 1)       # wide
    elif name in ("choir", "strings"):
        x = flt(x, "high", 220)
    elif name == "music box":
        wob = np.arange(total) + 26 * np.sin(2 * np.pi * .7 * np.arange(total) / SR)       # a worn-out tape
        x = np.stack([np.interp(wob, np.arange(total), x[:, c]) for c in (0, 1)], 1)
    p = np.percentile(np.abs(x[np.abs(x) > 1e-4]), 99.5) if (np.abs(x) > 1e-4).any() else 1
    return name, x / p


def room(x, seconds, mix, dark=5000):
    n = int(seconds * SR)
    rng = np.random.default_rng(2)
    ir = flt(rng.normal(size=(n, 2)) * np.exp(-np.arange(n) / SR * 5.5 / seconds)[:, None], "low", dark)
    ir[:int(.012 * SR)] = 0
    ir /= np.sqrt((ir ** 2).sum(0))
    return x + mix * np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1)


def bank(name):
    file, up = BANKS[name]
    path = [f for f in os.listdir(VOICES) if f.endswith(file)][0]
    return {k - up: v for k, v in dwp.load(os.path.join(VOICES, path)).items()}


def sing(job):
    """Plays a chromatic: one recorded sample per note, looped at its own loop points if held."""
    name, notes, total = job
    smp, out = bank(name), np.zeros((total, 2))
    for i, n in enumerate(notes):
        s = smp[n["m"]]
        x = s["x"][int(np.argmax(np.abs(s["x"]).max(1) > .01)):].astype(np.float64)
        x /= np.sqrt((x[2000:30000] ** 2).mean()) * 6
        want = int((n["len"] * .97 + .035) * SR)
        if i + 1 < len(notes):
            want = min(want, int((notes[i + 1]["t"] - n["t"] + .012) * SR))
        a, z = int(len(x) * .45), int(len(x) * .85)
        while len(x) < want:                                    # crossfaded loop
            f = 2600
            add = x[a:z].copy()
            add[:f] *= np.linspace(0, 1, f)[:, None]
            head = x[:z].copy()
            head[-f:] *= np.linspace(1, 0, f)[:, None]
            y = np.zeros((len(head) + len(add) - f, 2))
            y[:len(head)] += head
            y[len(head) - f:] += add
            x, z = y, len(y) - f
        x = x[:want].copy()
        x[:90] *= np.linspace(0, 1, 90)[:, None]
        r = min(want, int(.022 * SR))
        x[-r:] *= np.linspace(1, 0, r)[:, None] ** 1.5
        j = int(n["t"] * SR)
        m = min(want, total - j)
        out[j:j + m] += x[:m] * (1.08 if n["slot"] % 8 == 0 else .95)
    return name, out


def render(s):
    """Returns (instrumental, {part: stem}, {voice: stem})."""
    total = int((s.length() + 2.5) * SR)
    beats = {x["kind"]: x["start"] * 16 * STEP for x in s.sections}
    opp, bf = s.note_list("opp"), s.note_list("bf")
    with Pool(4) as pool:
        a = pool.map_async(stem, [(k, v, total) for k, v in s.parts.items()], chunksize=1)
        b = pool.map_async(sing, [("jeffy", opp, total), ("marvin", bf, total), ("marvin_fx", bf, total)], chunksize=1)
        stems, vox = dict(a.get()), dict(b.get())
    duck = np.ones(total)
    shape = 1 - np.exp(-np.arange(int(.16 * SR)) / SR * 22)
    for t, _, _, _ in s.parts["kick"]:
        i = int(t * STEP * SR)
        m = min(len(shape), total - i)
        duck[i:i + m] = np.minimum(duck[i:i + m], shape[:m])
    for k in stems:
        x = stems[k] * GAIN[k]
        if k in DUCKED:
            x = x * (1 - DUCKED[k] * (1 - duck))[:, None]
        if k in ("choir", "strings", "tubular bell", "music box", "orchestra hit", "low strings"):
            x = room(x, 2.6, .45)
        elif k in ("snare", "piano", "crash"):
            x = room(x, .9, .16)
        stems[k] = x
    # effects that glue the arrangement together
    fx = np.zeros((total, 2))
    rng = np.random.default_rng(9)
    for name in ("verse", "drop1", "drop"):                     # rising noise into each part
        i, n = int(beats[name] * SR), int(16 * STEP * (3 if name == "drop" else 1.5) * SR)
        if name == "drop":
            i -= int(16 * STEP * SR)
        x = np.arange(n) / n
        up = flt(rng.normal(size=(n, 2)), "high", 1500) * (x ** 2.4)[:, None] * .13
        up += (np.sin(2 * np.pi * np.cumsum(180 + 1100 * x ** 2) / SR) * x ** 2 * .10)[:, None]
        fx[i - n:i] += up
    for name in ("drop1", "drop", "outro"):                     # low impact
        i, n = int(beats[name] * SR), int(1.6 * SR)
        x = np.arange(n) / SR
        fx[i:i + n] += (np.tanh(2 * np.sin(2 * np.pi * np.cumsum(34 + 60 * np.exp(-x * 7)) / SR)) * np.exp(-x * 2.6) * .55)[:, None]
    i = int((beats["drop"] - 16 * STEP) * SR)                    # the scare: one bar of cluster and scraping strings
    n = int(16 * STEP * SR)
    x = np.arange(n) / SR
    scream = sum(np.sin(2 * np.pi * np.cumsum(f * (1 + .02 * np.sin(2 * np.pi * (11 + q) * x) + .10 * x)) / SR) for q, f in enumerate((932, 988, 1047, 1319, 1397, 1976)))
    fx[i:i + n] += np.tanh(.8 * scream + .8 * flt(rng.normal(size=n), "band", [700, 5000]))[:, None] * (np.minimum(1, x * 200) * np.minimum(1, (x[-1] - x) * 30))[:, None] * .5
    stems["effects"] = fx
    raw = sum(stems.values())
    glue = .66
    inst = np.tanh(raw * glue * 1.25) / np.tanh(1.25)
    # voices: clean first, then the gritty Marvin and a growl under Jeffy join for the ending
    late = np.zeros(total)
    late[int(beats["drop"] * SR):] = 1
    j, m = vox["jeffy"], vox["marvin"] + .55 * vox["marvin_fx"] * late[:, None]
    j = j + .22 * np.tanh(6 * flt(j, "low", 2600)) * (.35 + .65 * late)[:, None]
    done = {}
    for k, x, pan in (("jeffy", j, -.12), ("marvin", m, .12)):
        x = flt(x, "high", 130)
        x = np.tanh(1.7 * x) / np.tanh(1.7)
        e = int(3 * STEP * SR)
        echo = np.zeros_like(x)
        echo[e:] = .16 * flt(x[:-e], "low", 3500)[:, ::-1]
        done[k] = room(x + echo, 1.1, .13) * np.array([1 - pan, 1 + pan]) * .8
    return inst, stems, done


def write_wav(path, x):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def save_ogg(x, path, peak):
    x = np.tanh(x * peak)                   # a soft ceiling, so nothing clips
    with tempfile.TemporaryDirectory() as d:
        write_wav(d + "/a.wav", x)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", d + "/a.wav", "-c:a", "libvorbis", "-q:a", "6", path], check=True)
