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
from functools import lru_cache
from multiprocessing import Pool
from multiprocessing.pool import ThreadPool

import mido
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

import dwp
import music
import words

SR, BPM = 44100, 175
STEP = 60 / BPM / 4                       # one 16th in seconds
INST, VOX = .70, .70                      # how loud the band and the voices are in every export
E = 60                                    # E4: 0 in the melodies below
SF = "/usr/share/sounds/sf3/MuseScore_General_Full.sf3"
VOICES = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "aethos-private", "voices")
# bank file, how far its keys sit above the note they sound
BANKS = {"jeffy": ("Carrmay_-_Jeffy.dwp", 12), "marvin": ("Marvin_No_FX.dwp", 1), "marvin_fx": ("-marvin.dwp", 12)}

# chords as semitones above the home note (C). Minor, major six, minor four, and a five that wants to go home.
Em, C, Am, B, G = (0, 3, 7), (8, 12, 15), (5, 8, 12), (7, 11, 14), (3, 7, 10)
VERSE, CHORUS = [Em, C, Am, B], [Em, G, C, B]

# ---- the lyrics: one part of the song, the quiet middle. "-" splits a word into the notes it is sung on.
# Tunes: degree/length in 16ths, "_/2" is a rest.
LINES = {
    "v1": ("dad-dy dad-dy who's be-hind the wall", "7/3 7/1 7/3 3/1 3/2 3/2 7/2 7/2 8/12"), "v2": ("I can hear it breath-ing down the hall", "8/2 8/2 12/3 8/1 8/2 7/2 5/2 5/2 7/12"),
    "v3": ("it wears your face it knows my name", "7/2 12/4 7/2 12/6 _/2 8/2 12/4 8/2 3/6"), "v4": ("and ev-ery night it looks the same", "5/2 8/2 8/2 12/4 8/2 8/2 5/2 7/12"),
    "v5": ("lis-ten here there's no-thing there", "0/2 0/2 7/4 3/2 3/2 2/4 3/12"), "v6": ("just a draft up-on the stair", "5/2 5/2 8/4 5/2 5/2 3/4 2/12"),
    "v7": ("I locked the door I shut the light", "0/2 7/4 3/2 7/6 _/2 3/2 8/4 3/2 0/6"), "v8": ("so who is sing-ing here to-night", "5/2 8/4 5/2 8/2 8/2 5/2 5/2 7/12")}
# slow tunes without words
SLOW = {"dream": "7/4 7/4 3/2 3/2 7/4 3/14 _/2 5/2 5/2 8/4 5/2 5/2 3/4 2/14", "bed": "7/2 7/2 12/4 7/2 7/2 3/4 3/14 _/2 5/2 5/2 8/4 5/4 5/2 3/2 2/14",
        "cry": "12/6 11/2 7/8 12/4 15/4 12/8 8/4 12/4 8/4 5/4 11/8 7/7", "never": "7/4 7/4 12/4 7/4 8/4 8/4 12/4 8/4 5/8 8/4 12/4 7/4 11/4 14/7"}
# the singing without words, four bars each: (16th, length, degree). The verse ones first.
VA = [(0, 2, 7), (3, 1, 7), (4, 2, 3), (6, 2, 7), (8, 3, 12), (11, 1, 11), (12, 4, 7), (16, 2, 8), (19, 1, 8), (20, 2, 7), (22, 2, 8), (24, 3, 12), (27, 1, 8), (28, 4, 3),
      (32, 2, 5), (34, 2, 8), (36, 2, 12), (38, 2, 8), (40, 2, 5), (42, 2, 8), (44, 4, 12), (48, 3, 11), (51, 3, 7), (54, 2, 2), (56, 6, 7), (62, 2, 5)]
VB = [(0, 1, 0), (1, 1, 3), (2, 2, 7), (4, 1, 0), (5, 1, 3), (6, 2, 7), (8, 2, 12), (10, 2, 7), (12, 2, 3), (14, 2, 7), (16, 1, 0), (17, 1, 3), (18, 2, 8), (20, 1, 0), (21, 1, 3), (22, 2, 8), (24, 2, 12), (26, 2, 8), (28, 4, 3),
      (32, 1, 5), (33, 1, 8), (34, 2, 12), (36, 1, 5), (37, 1, 8), (38, 2, 12), (40, 2, 8), (42, 2, 5), (44, 2, 8), (46, 2, 12), (48, 2, 11), (50, 2, 7), (52, 2, 11), (54, 2, 14), (56, 8, 11)]
VC = [(0, 2, 12), (2, 2, 7), (4, 1, 12), (5, 1, 12), (6, 2, 7), (8, 2, 15), (10, 2, 12), (12, 4, 7), (16, 2, 12), (18, 2, 8), (20, 1, 12), (21, 1, 12), (22, 2, 8), (24, 2, 15), (26, 2, 12), (28, 4, 8),
      (32, 2, 12), (34, 2, 8), (36, 1, 12), (37, 1, 12), (38, 2, 5), (40, 2, 8), (42, 2, 12), (44, 2, 8), (46, 2, 5), (48, 2, 7), (50, 2, 11), (52, 2, 14), (54, 2, 11), (56, 2, 7), (58, 2, 5), (60, 4, 2)]
VD = [(0, 3, 7), (3, 1, 3), (4, 2, 0), (6, 2, 3), (8, 1, 7), (9, 1, 7), (10, 2, 12), (12, 2, 7), (14, 2, 3), (16, 3, 8), (19, 1, 3), (20, 2, 0), (22, 2, 3), (24, 1, 8), (25, 1, 8), (26, 2, 12), (28, 2, 8), (30, 2, 3),
      (32, 3, 8), (35, 1, 5), (36, 2, 0), (38, 2, 5), (40, 1, 8), (41, 1, 8), (42, 2, 12), (44, 2, 8), (46, 2, 12), (48, 2, 14), (50, 2, 11), (52, 2, 7), (54, 2, 11), (56, 8, 7)]
# the hook of the big part, and its busier answer
H1 = [(0, 3, 12), (3, 3, 7), (6, 2, 12), (8, 3, 15), (11, 1, 14), (12, 4, 12), (16, 3, 10), (19, 3, 7), (22, 2, 10), (24, 3, 15), (27, 1, 12), (28, 4, 10),
      (32, 3, 12), (35, 3, 8), (38, 2, 12), (40, 3, 15), (43, 1, 14), (44, 4, 12), (48, 2, 11), (50, 2, 14), (52, 2, 11), (54, 2, 7), (56, 6, 11), (62, 2, 7)]
H2 = [(0, 1, 12), (1, 1, 12), (2, 2, 7), (4, 1, 12), (5, 1, 12), (6, 2, 15), (8, 2, 12), (10, 2, 7), (12, 2, 3), (14, 2, 7), (16, 1, 10), (17, 1, 10), (18, 2, 7), (20, 1, 10), (21, 1, 10), (22, 2, 15), (24, 2, 10), (26, 2, 7), (28, 4, 3),
      (32, 1, 12), (33, 1, 12), (34, 2, 8), (36, 1, 12), (37, 1, 12), (38, 2, 15), (40, 2, 12), (42, 2, 8), (44, 2, 3), (46, 2, 8), (48, 2, 7), (50, 2, 11), (52, 2, 14), (54, 2, 11), (56, 8, 7)]
# fast runs
R1 = [(0, 2, 12), (2, 1, 12), (3, 1, 7), (4, 2, 12), (6, 2, 15), (8, 2, 12), (10, 1, 12), (11, 1, 7), (12, 2, 3), (14, 2, 7),
      (16, 2, 8), (18, 1, 8), (19, 1, 3), (20, 2, 8), (22, 2, 12), (24, 2, 8), (26, 1, 8), (27, 1, 3), (28, 2, 0), (30, 2, 3),
      (32, 2, 12), (34, 1, 12), (35, 1, 8), (36, 2, 12), (38, 2, 5), (40, 1, 5), (41, 1, 8), (42, 1, 12), (43, 1, 8), (44, 2, 5), (46, 2, 8),
      (48, 2, 11), (50, 1, 11), (51, 1, 7), (52, 2, 11), (54, 2, 14), (56, 2, 11), (58, 2, 7), (60, 4, 2)]
R2 = [(0, 1, 7), (1, 1, 7), (2, 2, 12), (4, 1, 7), (5, 1, 7), (6, 2, 3), (8, 3, 7), (11, 1, 3), (12, 2, 0), (14, 2, 3),
      (16, 1, 8), (17, 1, 8), (18, 2, 12), (20, 1, 8), (21, 1, 8), (22, 2, 3), (24, 3, 8), (27, 1, 7), (28, 2, 3), (30, 2, 0),
      (32, 1, 8), (33, 1, 8), (34, 2, 12), (36, 1, 8), (37, 1, 8), (38, 2, 5), (40, 3, 12), (43, 1, 8), (44, 2, 5), (46, 2, 0),
      (48, 2, 2), (50, 2, 7), (52, 2, 11), (54, 2, 14), (56, 6, 11), (62, 2, 7)]
# the lullaby that runs through the whole song, four bars
THEME = [(0, 4, 7), (4, 4, 12), (8, 4, 11), (12, 4, 7), (16, 4, 8), (20, 4, 7), (24, 8, 3), (32, 4, 5), (36, 4, 8), (40, 4, 12), (44, 4, 8), (48, 4, 11), (52, 4, 7), (56, 8, 2)]
THEME2 = [(0, 4, 7), (4, 4, 12), (8, 4, 11), (12, 4, 7), (16, 4, 10), (20, 4, 7), (24, 8, 3), (32, 4, 8), (36, 4, 12), (40, 4, 15), (44, 4, 12), (48, 4, 11), (52, 4, 14), (56, 8, 7)]


def bars(m, first, n=1):
    """n bars out of a melody, moved to start at 0."""
    return [(s - first * 16, l, d) for s, l, d in m if first * 16 <= s < (first + n) * 16]


def below(m, chords):
    """The same rhythm on the next chord note down, for duets."""
    out = []
    for t, ln, d in m:
        tones = [c % 12 + o for c in chords[t // 16] for o in (-12, 0, 12)]
        out.append((t, ln, max(n for n in tones if n <= d - 3)))
    return out


def tune(text):
    """"7/4 _/2 ..." -> [(16th, length, degree)]"""
    out, t = [], 0
    for q in text.split():
        d, ln = q.split("/")
        if d != "_":
            out.append((t, int(ln), int(d)))
        t += int(ln)
    return out


class Track(music.Song):
    """Arrangement plus parts. Notes in phrases are semitones above the home note."""

    def __init__(self, title, folder):
        super().__init__(title, folder, BPM, 4, E, seed=7)
        self.parts = {}
        self.lyrics = []                                        # (who, bar, syllables, notes)

    def deg(self, d):
        return self.vroot + d

    def add(self, part, t, length, key, vel=.8):
        self.parts.setdefault(part, []).append((t, length, key, vel))

    def chord_part(self, part, t, length, chord, low=60, vel=.7):
        for c in chord:
            self.add(part, t, length, low + (E + c - low) % 12, vel)

    def words(self, who, line, bar, up=0, harmony=False, mel=None):
        text, mel = LINES[line][0], LINES[mel or line][1]
        notes = [(t, ln, d + up) for t, ln, d in tune(mel)]
        syl = text.replace("-", "- ").split()
        assert len(syl) == len(notes), (line, len(syl), len(notes))
        self.sing(who, notes, bar, harmony=harmony)
        self.lyrics.append((who, bar, syl, notes))


def subtitles(s):
    """For the game: [start ms, end ms, who (0 opponent, 1 player, 2 both), line, [[ms, letters sung so far], ...]]"""
    out = []
    for who, bar, syl, notes in sorted(s.lyrics, key=lambda q: (q[1], q[0] != "bf")):
        ms = lambda t: round((bar * 16 + t) * STEP * 1000)
        if out and out[-1][0] == ms(0):
            out[-1][2] = 2
            continue
        text, marks = "", []
        for q, (t, _, _) in zip(syl, notes):
            text += q[:-1] if q.endswith("-") else q + " "
            marks.append([ms(t), len(text.rstrip())])
        out.append([ms(0), ms(notes[-1][0] + notes[-1][1]) + 250, 0 if who == "opp" else 1, text.strip(), marks])
    for a, b in zip(out, out[1:]):
        a[1] = min(a[1], b[0] - 10)
    return out


def make(title="Voiles", folder="song-one"):
    s = Track(title, folder)
    at = {}
    for kind, n, prog in (("intro", 24, VERSE), ("verse", 16, VERSE), ("grin", 8, VERSE), ("drop1", 16, CHORUS), ("quiet", 20, VERSE), ("drop", 33, VERSE), ("outro", 5, VERSE)):
        at[kind] = s.bar
        s.section(kind, n, prog, 1)
    last = s.sections[-2]
    last["chords"] = list(last["chords"][:24]) + CHORUS * 2 + [Em]
    lift = lambda kind, i: 2 if kind == "drop" and i >= 24 else 0    # the last chorus goes up

    # ---- voices
    def v(who, m, kind, i, harmony=False):
        s.sing(who, [(t, ln, d + lift(kind, i)) for t, ln, d in m], at[kind] + i, harmony=harmony)
    for who, m, kind, i in (("opp", tune(SLOW["dream"]), "intro", 8), ("bf", tune(SLOW["bed"]), "intro", 12),
                            ("opp", VA, "verse", 0), ("bf", VA, "verse", 4), ("opp", VC, "verse", 8), ("bf", VD, "verse", 12),
                            *[("opp" if i % 2 == 0 else "bf", bars((VB, VC)[i // 4], i % 4), "grin", i) for i in range(6)],
                            *[("opp", [q for q in bars(VC, i % 4) if q[0] < 8], "grin", i) for i in (6, 7)],
                            ("opp", H1, "drop1", 0), ("bf", H1, "drop1", 4), ("opp", H2, "drop1", 8), ("bf", H2, "drop1", 12),
                            ("opp", R1, "drop", 0), ("bf", R2, "drop", 4), ("opp", VB, "drop", 8), ("bf", VC, "drop", 12),
                            ("opp", tune(SLOW["cry"]), "drop", 16), ("bf", tune(SLOW["never"]), "drop", 20)):
        v(who, m, kind, i)
    for i in (6, 7):                                             # half a bar each
        v("bf", [q for q in bars(VC, i % 4) if q[0] >= 8], "grin", i)
    for i, m in ((24, H1), (28, H2)):                            # the last time: both at once
        v("bf", m, "drop", i)
        v("opp", below(m, CHORUS), "drop", i, harmony=True)
    v("bf", [(0, 12, 12)], "drop", 32)
    v("opp", [(0, 12, 7)], "drop", 32, harmony=True)
    for n in range(8):                                           # the lyrics part
        s.words("opp" if n < 4 else "bf", f"v{n + 1}", at["quiet"] + 2 * n)

    # ---- instruments
    low = lambda c: 28 + (E + c - 28) % 12                       # bass notes, E1 to D#2
    for x in s.sections:
        kind, first = x["kind"], x["start"]
        for i in range(x["bars"]):
            b, up = (first + i) * 16, lift(kind, i)
            ch = tuple(c + up for c in x["chords"][i])
            root = low(ch[0])
            theme = [(t, ln, d + up) for t, ln, d in bars(THEME2 if x["chords"][i] in (G,) or kind == "drop1" or up else THEME, i % 4)]
            tops = [E + 12 + c for c in sorted(c % 12 for c in ch)]                   # the chord, one octave up, for patterns
            if kind in ("intro", "outro"):
                n = i if kind == "intro" else 0
                for t, ln, d in theme:
                    if n < 16:
                        s.add("music box", b + t, ln, E + 12 + d, .62)
                if n >= 2 or kind == "outro":
                    s.chord_part("pad", b, 16, ch, 48, .5 + .02 * n)
                if n >= 4:
                    for k, q in enumerate((0, 1, 2, 1) * 2):
                        s.add("piano", b + 2 * k, 4, E - 12 + sorted(ch)[q], .42 + .1 * (k == 0) + .012 * n)
                if n >= 8 and i % 2 == 0:
                    s.add("sub", b, 30, root, .6)
                if 8 <= n < 16:
                    s.chord_part("choir", b, 16, ch, 55, .35 + .02 * (n - 8))
                if n >= 16:                                      # the argument: everything creeps up
                    j = n - 16
                    for k in range(0, 16, 2 if j < 4 else 1):
                        s.add("staccato", b + k, 1, tops[(0, 1, 2, 1)[k // (2 if j < 4 else 1) % 4]], .34 + .07 * j + .1 * (k % 4 == 0))
                    s.chord_part("tremolo", b, 16, ch, 60, .2 + .1 * j)
                    s.add("low strings", b, 16, root + 12, .4 + .06 * j)
                    for k in (0, 3, 8, 11):
                        s.add("heart", b + k, 2, 36, .9 if k in (0, 8) else .55)
                    if j >= 4:
                        for k in range(0, 16, 4 if j < 6 else 2):
                            s.add("timpani", b + k, 2, root + 12, .35 + .09 * (j - 4) + k * .008)
                    if j == 7:
                        for k in range(8, 16):
                            s.add("snare", b + k, 1, 38, .3 + (k - 8) * .09)
                if kind == "outro" and i == 0:
                    s.add("tubular bell", b, 16, E - 12 + 7 - 7, .9)
                continue
            if kind == "quiet" and i == 19:
                continue
            if kind == "drop" and i == 32:
                s.chord_part("brass", b, 12, ch, 48, 1)
                s.chord_part("choir", b, 14, ch, 60, 1)
                s.chord_part("guitar", b, 14, (ch[0], ch[2]), root + 12, 1)
                for part in ("reese", "sub"):
                    s.add(part, b, 14, root, 1)
                s.add("kick", b, 2, 36, 1)
                s.add("crash", b, 8, 49, 1)
                s.add("tubular bell", b, 16, E - 12 + ch[0], 1)
                continue
            if kind == "quiet":
                for t, ln, d in theme:
                    s.add("music box", b + t, ln, E + 12 + d, .5)
                s.chord_part("pad", b, 16, ch, 48, .5)
                if i >= 4:
                    s.chord_part("choir", b, 16, ch, 55, .35 + .03 * (min(i, 15) - 4))
                for k, q in enumerate((0, 1, 2, 1) * 2):
                    s.add("piano", b + 2 * k, 4, E - 12 + sorted(ch)[q], .4 + .1 * (k == 0))
                for k, v in ((0, .9), (3, .5)):
                    s.add("heart", b + k, 2, 36, v)
                if i % 2 == 0:
                    s.add("sub", b, 30, root, .6)
                if 8 <= i < 16:                                  # Marvin's half walks a little faster
                    for k in range(0, 16, 4):
                        s.add("pizzicato", b + k, 2, E + sorted(ch)[(0, 2, 1, 2)[k // 4]], .5)
                        s.add("hat", b + k + 2, 1, 42, .35)
                if i >= 16:
                    s.chord_part("tremolo", b, 16, ch, 60 + 5 * (i - 16), .5 + .2 * (i - 16))
                    for k in range(0, 16, (4, 2, 1)[i - 16]):
                        s.add("snare", b + k, 1, 38, .25 + .2 * (i - 16) + k * .015)
                        s.add("timpani", b + k, 1, root + 12, .4 + .2 * (i - 16))
                continue
            # ---- full band
            big, slam, final = kind in ("drop1", "drop"), kind == "drop" and 16 <= i < 24, kind == "drop" and i >= 24
            half = (kind == "verse" and i < 8) or slam
            fill = i % 8 == 7
            if i % 8 == 0 or (big and i % 4 == 0):
                s.add("crash", b, 8, 49, .9)
            if half:
                ks, sn, gh = (0, 6, 10) if i % 2 == 0 else (0, 3, 10), (8,), (15,)
            elif big:
                ks, sn, gh = ((0, 2, 6, 10, 11), (0, 3, 6, 8, 10), (0, 2, 6, 10, 11), (0, 3, 8, 10, 14))[i % 4], (4, 12), (7, 9)
            else:
                ks, sn, gh = ((0, 6, 10), (0, 3, 10))[i % 2], (4, 12), (9, 15)
            if fill:
                sn, gh = (*[k for k in sn if k < 12], 12, 13, 14, 15), ()
            for k in ks:
                s.add("kick", b + k, 1, 36, 1 if k % 8 == 0 else .88)
            for k in sn:
                s.add("snare", b + k, 1, 38, 1 if k in (4, 8, 12) else .75)
            for k in gh:
                s.add("snare", b + k, 1, 38, .25)
            for k in range(0, 16, 2 if half or not big else 1):
                if big and k % 4 == 2:
                    s.add("open hat", b + k, 1, 46, .7)
                else:
                    s.add("hat", b + k, 1, 42, .75 if k % 4 == 0 else .5 if k % 2 == 0 else .32)
            if big and not slam:
                for k in (0, 4, 8, 12):
                    s.add("ride", b + k, 1, 51, .6)
            # bass: with the kick, always on notes of the chord
            fig = ((0, 5.8, 0), (6, 3.8, 0), (10, 5.8, 0)) if half else ((0, 1.9, 0), (2, 1.9, 0), (4, 1.9, 12), (6, 1.9, 0), (8, 1.9, 0), (10, 1.9, 0), (12, 1.9, 12), (14, 1.9, 7)) if big else \
                  ((0, 2.9, 0), (3, 2.9, 0), (6, 1.9, 12), (8, 2.9, 0), (11, 2.9, 0), (14, 1.9, 7))
            for k, ln, o in fig:
                s.add("reese", b + k, ln, root + o, .9)
                s.add("sub", b + k, ln, root if o == 12 else root + o, .9)
            # harmony
            s.chord_part("pad", b, 16, ch, 48, .45)
            if kind == "verse":
                for k, q in enumerate((0, 2, 1, 2) * 2 if i < 8 else (0, 1, 2, 1) * 2):
                    s.add("pizzicato" if i < 8 else "piano", b + 2 * k, 2, (E if i < 8 else E - 12) + sorted(ch)[q], .6 + .12 * (k == 0))
                if i >= 8:
                    s.chord_part("guitar", b, 15, (ch[0], ch[0] + 7), root + 12, .8)
                if i % 4 == 3:
                    s.chord_part("tremolo", b + 8, 8, ch, 60, .6)
                continue
            if kind == "grin":
                for k in range(16):
                    s.add("staccato", b + k, 1, tops[(0, 1, 2, 1)[k % 4]], .5 + .04 * i + .12 * (k % 4 == 0))
                s.chord_part("tremolo", b, 16, ch, 60, .35 + .07 * i)
                for k in ((0, 8) if i < 4 else (0, 4, 8, 12)):
                    s.chord_part("guitar", b + k, 3, (ch[0], ch[0] + 7), root + 12, .85)
                continue
            for k, ln in ((0, 7.5), (8, 7.5)) if slam else ((0, 2.8), (3, 2.8), (6, 1.8), (8, 2.8), (11, 2.8), (14, 1.8)):
                s.chord_part("guitar", b + k, ln, (ch[0], ch[0] + 7), root + 12, .95)
            s.chord_part("choir", b, 16, ch, 60, .8)
            s.chord_part("brass", b, 7 if not slam else 15, ch, 48, .75)
            if not slam:
                for k in range(0, 16, 1 if final else 2):
                    s.add("staccato", b + k, 1, tops[(0, 1, 2, 1)[k // (1 if final else 2) % 4]], .6 + .12 * (k % 4 == 0))
            for t, ln, d in theme:                               # the lullaby, now huge
                s.add("violins", b + t, ln, E + 12 + d, .7)
                if kind == "drop1" or final:
                    s.add("music box", b + t, ln, E + 24 + d, .5)
            if i % 4 == 0:
                s.add("tubular bell", b, 12, E - 12 + ch[0], .8)
            if fill:
                for k in range(8, 16):
                    s.add("timpani", b + k, 1, root + 12, .4 + (k - 8) * .07)
    return s


# ------------------------------------------------------------------ sound
MS, FL = "/usr/share/sounds/sf2/MuseScore_General_Full.sf2", "/usr/share/sounds/sf2/FluidR3_GM.sf2"
# part: (layers of (soundfont, GM program, level, octave shift), seconds it needs to speak up, so it is started that much early)
LAYERS = {"choir": ([(MS, 52, 1, 0), (FL, 52, .7, 0), (FL, 53, .35, 0)], .085), "low strings": ([(MS, 43, .6, 0), (MS, 48, 1, 0)], .078), "piano": ([(MS, 0, 1, 0)], .002),
          "music box": ([(MS, 10, 1, 0), (FL, 10, .4, 0)], .002), "tubular bell": ([(MS, 14, 1, 0)], .002), "tremolo": ([(MS, 44, 1, 0), (FL, 44, .5, 0)], .068),
          "pizzicato": ([(MS, 45, 1, 0)], .012), "staccato": ([(MS, 48, 1, 0), (FL, 48, .5, 0), (MS, 45, .5, 0)], .03), "violins": ([(MS, 48, 1, 0), (FL, 48, .6, 0), (MS, 48, .5, -12)], .08),
          "brass": ([(MS, 57, 1, 0), (MS, 61, .6, 0)], .05), "timpani": ([(MS, 47, 1, 0)], .004), "guitar": ([(MS, 27, 1, 0)], .004)}
PROGRAMS = {k: v[0][0][1] for k, v in LAYERS.items()}
DRUMS = {"kick": 36, "snare": 38, "hat": 42, "open hat": 46, "crash": 49, "ride": 51, "heart": 36}
KIT = "/usr/share/hydrogen/data/drumkits/ForzeeStereo"            # real drums, each recorded at several strengths
HITS = {"kick": "Kick", "snare": "Snare", "hat": "HiHatClosed", "open hat": "HiHatOpen", "crash": "Crash18", "ride": "Ride"}
SYNTHS = ("heart", "reese", "sub", "pad")
GAIN = {"choir": .34, "low strings": .34, "piano": .40, "music box": .30, "tubular bell": .30, "guitar": .36, "tremolo": .30, "pizzicato": .40, "staccato": .30, "violins": .34,
        "brass": .30, "timpani": .38, "kick": .68, "snare": 1.0, "hat": .26, "open hat": .28, "crash": .42, "ride": .20, "heart": .7, "reese": .36, "sub": .29, "pad": .20}
DUCKED = {"reese": .6, "sub": .8, "choir": .3, "pad": .5, "guitar": .35, "brass": .3}
ROOMY = {"choir": .5, "tremolo": .45, "tubular bell": .6, "music box": .6, "low strings": .4, "pizzicato": .45, "timpani": .4, "staccato": .35, "violins": .45, "brass": .4, "piano": .35, "pad": .3}


def flt(x, kind, f, order=2):
    return sosfilt(butter(order, f, btype=kind, fs=SR, output="sos"), x, axis=0)


def midi_file(parts, path, programs=None):
    """One MIDI track per part; drums go on channel 10."""
    mf = mido.MidiFile(ticks_per_beat=96)
    head = mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(BPM), time=0)])
    mf.tracks.append(head)
    ch = 0
    for name, notes in parts.items():
        drum = programs[name] == "drums" if programs else name in DRUMS
        c = 9 if drum else ch
        if not drum:
            ch = ch + 1 if ch != 8 else 10
            ch = min(ch, 15)
        tr = mido.MidiTrack([mido.MetaMessage("track_name", name=name, time=0), mido.Message("program_change", channel=c, program=16 if drum else programs[name] if programs else PROGRAMS.get(name, 81), time=0)])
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
    layers, early = LAYERS[name]
    out = np.zeros((total, 2))
    for sf, prog, level, octave in layers:
        with tempfile.TemporaryDirectory() as d:
            midi_file({name: [(max(0, t - early / STEP), ln, k + octave, v) for t, ln, k, v in notes]}, d + "/a.mid", {name: prog})
            subprocess.run(["fluidsynth", "-niq", "-R", "0", "-C", "0", "-g", "0.6", "-r", str(SR), "-F", d + "/a.wav", sf, d + "/a.mid"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            x = read_wav(d + "/a.wav")
        n = min(total, len(x))
        out[:n] += x[:n] * level
    return name, out


def amp(x):
    """A guitar amp: tighten, drive hard in two stages, then a speaker cabinet."""
    x = flt(x, "high", 130)
    x = x / (np.percentile(np.abs(x), 99) + 1e-9)
    x = x + .8 * flt(x, "band", [600, 2200])
    x = np.tanh(9 * x + .15) - np.tanh(.15)
    x = np.tanh(2.2 * flt(x, "high", 90))
    return flt(flt(flt(x, "low", 4300), "low", 5200), "high", 85) + .5 * flt(x, "band", [1800, 3400]) - .35 * flt(x, "band", [330, 520])


def one(name, k, ln, rng):
    """One synthesized note, stereo."""
    n = int(.4 * SR) if name == "heart" else int((ln * STEP + (.5 if name == "pad" else .02)) * SR)
    x, f = np.arange(n) / SR, 440 * 2 ** ((k - 69) / 12)
    if name == "heart":
        y = np.sin(2 * np.pi * np.cumsum(42 + 40 * np.exp(-x * 30)) / SR) * np.exp(-x * 12)
    elif name == "sub":
        y = np.tanh(1.3 * np.sin(2 * np.pi * f * x))
    else:                                                       # bass and pad: detuned saws, a different set in each ear
        y = np.zeros((n, 2))
        wide = (-12, -5, 0, 6, 13) if name == "reese" else (-11, -4, 3, 10)
        for c in (0, 1):
            w = sum(2 * ((x * f * 2 ** (dt / 1200) + ph) % 1) - 1 for dt, ph in zip(wide, rng.uniform(0, 1, 5))) / 3
            if name == "reese":
                w = flt(w, "low", 420) * 1.3 + flt(w, "band", [420, 2600]) * (.35 + .65 * np.exp(-x * 9))
                y[:, c] = flt(np.tanh(2.2 * w), "high", 70)
            else:
                y[:, c] = flt(flt(w, "low", 1300), "high", 120) * np.minimum(1, x * 4)
    r = min(n, int((.5 if name == "pad" else .012) * SR))
    y = y if y.ndim == 2 else np.stack([y, y], 1)
    y[-r:] *= np.linspace(1, 0, r)[:, None]
    y[:60] *= np.linspace(0, 1, 60)[:, None]
    return y


def synth(name, notes, total):
    out, cache, rng = np.zeros((total, 2)), {}, np.random.default_rng(1)
    for t, ln, k, vel in notes:
        key = (k, round(ln, 2)) if name != "heart" else 0
        if key not in cache:
            cache[key] = one(name, k, ln, rng)
        y = cache[key]
        i = int(t * STEP * SR)
        m = min(len(y), total - i)
        out[i:i + m] += y[:m] * vel
    return name, out


def drum_layer(job):
    """Plays the recorded kit: harder hits use harder recordings. Kick and snare get some weight and crack underneath."""
    name, notes, total = job
    files = sorted(f for f in os.listdir(KIT) if f.startswith(HITS[name] + "-") and f.endswith(".wav"))
    takes = []
    for f in files:
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(KIT, f), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, "<f4").reshape(-1, 2).astype(np.float64)
        x = x[max(0, int(np.argmax(np.abs(x).max(1) > .08 * np.abs(x).max())) - 20):]
        takes.append(x / np.abs(x).max())
    rng, out = np.random.default_rng(3), np.zeros((total, 2))
    order = np.argsort([float((x[:2000] ** 2).mean() * 0 + i) for i, x in enumerate(takes)])
    q = np.arange(int(.3 * SR)) / SR
    boom = np.sin(2 * np.pi * np.cumsum(47 + 150 * np.exp(-q * 42)) / SR) * np.exp(-q * 11)
    crack = (flt(rng.normal(size=len(q)), "high", 1800) * np.exp(-q * 30) * .35 + np.sin(2 * np.pi * np.cumsum(190 + 120 * np.exp(-q * 60)) / SR) * np.exp(-q * 24) * .6)
    for t, ln, _, v in notes:
        y = takes[order[min(len(takes) - 1, int(v * len(takes)))]] * v
        if name in ("hat", "open hat"):
            y = y[:int((.09 if name == "hat" else .2) * SR)].copy()
            y[-400:] *= np.linspace(1, 0, 400)[:, None]
        y = y[:int(3 * SR)]
        i = int(t * STEP * SR)
        m = min(len(y), total - i)
        out[i:i + m] += y[:m]
        add = {"kick": boom * 1.1, "snare": crack * .8}.get(name)
        if add is not None:
            m = min(len(add), total - i)
            out[i:i + m] += (add[:m] * v ** 1.5)[:, None]
    if name in ("kick", "snare"):
        out = np.tanh(1.7 * flt(out, "high", 35 if name == "kick" else 120))
    if name in ("hat", "open hat", "ride"):
        out = flt(out, "high", 4500)
    return name, out


def stem(job):
    name, notes, total = job
    if name in SYNTHS:
        x = synth(name, notes, total)[1]
    elif name in DRUMS:
        x = drum_layer(job)[1]
    elif name == "guitar":                                      # two takes, one in each ear
        rng = np.random.default_rng(4)
        sides = []
        for side in (0, 1):
            take = [(t + side * float(rng.uniform(.03, .10)), ln, k, min(1, v * float(rng.uniform(.9, 1)))) for t, ln, k, v in notes]
            d = soundfont((name, take, total))[1].mean(1)
            sides.append(amp(d if not side else np.interp(np.arange(total) * 1.0 + 25 * np.sin(np.arange(total) / SR * 2.1), np.arange(total), d)))
        x = np.stack([sides[0] + .25 * sides[1], sides[1] + .25 * sides[0]], 1)
    else:
        x = soundfont(job)[1]
        x = flt(x, "high", {"choir": 200, "tremolo": 180, "staccato": 180, "violins": 220, "music box": 300}.get(name, 45))
    p = np.percentile(np.abs(x[np.abs(x) > 1e-4]), 99.5) if (np.abs(x) > 1e-4).any() else 1
    return name, x / p


def room(x, seconds, mix, dark=5000):
    n = int(seconds * SR)
    rng = np.random.default_rng(2)
    ir = flt(rng.normal(size=(n, 2)) * np.exp(-np.arange(n) / SR * 5.5 / seconds)[:, None], "low", dark)
    ir[:int(.012 * SR)] = 0
    ir /= np.sqrt((ir ** 2).sum(0))
    return x + mix * np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1)


@lru_cache(None)
def bank(name):
    file, up = BANKS[name]
    path = [f for f in os.listdir(VOICES) if f.endswith(file)][0]
    return {k - up: v for k, v in dwp.load(os.path.join(VOICES, path)).items()}


def sing(job):
    """Plays a chromatic: one recorded sample per note, looped if held, with slides, scoops and vibrato."""
    name, notes, total, octave = job
    smp, out = bank(name), np.zeros((total, 2))
    for i, n in enumerate(notes):
        s = smp[n["m"] + octave]
        x = s["x"][int(np.argmax(np.abs(s["x"]).max(1) > .01)):].astype(np.float64)
        x /= np.sqrt((x[2000:30000] ** 2).mean()) * 6
        want = int((n["len"] * .97 + .035) * SR)
        if i + 1 < len(notes):
            want = min(want, int((notes[i + 1]["t"] - n["t"] + .012) * SR))
        q = np.arange(want) / SR
        prev = notes[i - 1] if i else None
        tied = prev is not None and n["t"] - prev["t"] - prev["len"] < .03
        jump = np.clip(prev["m"] - n["m"], -5, 5) if tied else 0
        bend = .8 * jump * np.exp(-q * 80) if tied else -.5 * np.exp(-q * 70)        # slide from the last note, or a tiny scoop
        if n["slots"] >= 3:
            bend = bend + .30 * np.sin(2 * np.pi * 5.8 * q) * np.clip((q - .11) * 7, 0, 1)
        pos = np.cumsum(2 ** (bend / 12))
        a, z = int(len(x) * .45), int(len(x) * .85)
        while len(x) < pos[-1] + 4:                             # crossfaded loop
            f = 2600
            add = x[a:z].copy()
            add[:f] *= np.linspace(0, 1, f)[:, None]
            head = x[:z].copy()
            head[-f:] *= np.linspace(1, 0, f)[:, None]
            y = np.zeros((len(head) + len(add) - f, 2))
            y[:len(head)] += head
            y[len(head) - f:] += add
            x, z = y, len(y) - f
        x = np.stack([np.interp(pos, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
        x[:90] *= np.linspace(0, 1, 90)[:, None]
        r = min(want, int(.022 * SR))
        x[-r:] *= np.linspace(1, 0, r)[:, None] ** 1.5
        j = int(n["t"] * SR)
        m = min(want, total - j)
        out[j:j + m] += x[:m] * (1.12 if n["slot"] % 8 == 0 or not tied else .94)
    return name + ("" if octave == 0 else str(octave)), out


def lyric(job):
    """One sung line: (who, bank, [(start, length, key)], words). Returns (start in samples, mono)."""
    who, name, notes, text = job
    line = words.timeline(text, [(t, ln) for t, ln, _ in notes], words.VOICE[who][0])
    t0 = line[0][1]
    seq = []
    for i, (t, ln, k) in enumerate(notes):                        # the recording runs on underneath; the mouth makes the gaps
        a = t0 if i == 0 else t
        z = notes[i + 1][0] if i + 1 < len(notes) and notes[i + 1][0] - t - ln < .12 else t + ln + .03
        seq.append(dict(t=a - t0, len=(z - a) / .97, m=k, slots=ln / STEP, slot=round(t / STEP)))
    end = notes[-1][0] + notes[-1][1] + .15
    x = sing((name, seq, int((end - t0) * SR), 0))[1].mean(1)
    y = words.press(x, line, who)
    y[-900:] *= np.linspace(1, 0, 900)
    return who, int(t0 * SR), y


def clips(s, total):
    """Recorded voice lines for the argument in the intro: aethos-private/voicelines/01 jeffy.wav, 02 marvin.mp3, ... played in order."""
    out = {"jeffy": np.zeros((total, 2)), "marvin": np.zeros((total, 2))}
    folder = os.path.join(os.path.dirname(VOICES), "voicelines")
    start = (s.sections[0]["start"] + 16) * 16 * STEP
    t, end = start, start + 7.5 * 16 * STEP
    for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        who = next((w for w in out if w in f.lower()), None)
        if who is None:
            continue
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(folder, f), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, "<f4").reshape(-1, 2).astype(np.float64)
        x = x / (np.sqrt((x ** 2).mean()) + 1e-9) * .16
        assert t + len(x) / SR <= end, f"voice lines are too long for the intro at {f}"
        out[who][int(t * SR):int(t * SR) + len(x)] += x
        t += len(x) / SR + .12
    return out


def atmosphere(s, total, beats):
    """Everything that isn't a note: breath, creaks, knocks, risers, the scream."""
    fx, rng = np.zeros((total, 2)), np.random.default_rng(9)
    bar = 16 * STEP

    def put(t, x, pan=0., gain=1.):
        i = int(t * SR)
        x = np.asarray(x)
        x = x if x.ndim == 2 else np.stack([x * (1 - max(0, pan)), x * (1 + min(0, pan))], 1)
        m = min(len(x), total - i)
        fx[i:i + m] += x[:m] * gain

    for name, last in (("intro", 8), ("quiet", 19), ("outro", 5)):
        for i in range(0, last, 2):                             # slow breathing, close to the ear
            n = int(1.9 * bar * SR)
            q = np.arange(n) / n
            air = flt(rng.normal(size=n), "band", [500, 1500]) * np.sin(np.pi * np.minimum(1, q * 2.2)) ** 2
            air += flt(rng.normal(size=n), "band", [300, 900]) * np.sin(np.pi * np.clip(q * 2.2 - 1.15, 0, 1)) ** 2 * 1.2
            put(beats[name] + i * bar, air, .5 if i % 4 else -.5, .07)
    put(beats["intro"] + 1.5 * bar, music.creak(1.6), -.7, .5)
    put(beats["intro"] + 5.2 * bar, music.creak(1.1), .8, .4)
    put(beats["quiet"] + 16.2 * bar, music.knock(), .7, .6)
    put(beats["quiet"] + 17.2 * bar, music.knock(), -.7, .8)
    for name, n_bars, g in (("verse", 2, .8), ("grin", 1, .5), ("drop1", 2, 1), ("scare", 3, 1)):       # rising air into each big moment
        t1 = beats["drop"] - bar if name == "scare" else beats[name]
        n = int(n_bars * bar * SR)
        q = np.arange(n) / n
        put(t1 - n_bars * bar, flt(rng.normal(size=(n, 2)), "high", 1800) * (q ** 2.6)[:, None] * .11, 0, g)
    for name in ("verse", "drop1", "drop", "outro"):            # low impact
        n = int(2.2 * SR)
        q = np.arange(n) / SR
        put(beats[name], np.tanh(2.4 * np.sin(2 * np.pi * np.cumsum(33 + 75 * np.exp(-q * 7)) / SR)) * np.exp(-q * 2.2), 0, .5)
    n = int(bar * SR)                                           # the scare
    q = np.arange(n) / SR
    scream = sum(np.sin(2 * np.pi * np.cumsum(f * (1 + .02 * np.sin(2 * np.pi * (11 + k) * q) + .10 * q)) / SR) for k, f in enumerate((932, 988, 1047, 1319, 1397, 1976)))
    put(beats["drop"] - bar, np.tanh(.8 * scream + .8 * flt(rng.normal(size=n), "band", [700, 5000])) * np.minimum(1, q * 200) * np.minimum(1, (q[-1] - q) * 30), 0, .36)
    return fx


def edits(x, s):
    """Cuts made to the whole band: a tape stop into the quiet part and a held breath before the first drop."""
    x, beat = x.copy(), 4 * STEP
    start = {q["kind"]: int(q["start"] * 4 * beat * SR) for q in s.sections}
    z, n = start["quiet"], int(beat * SR)
    q = np.arange(n) / n
    pos = np.cumsum((1 - q) ** 1.2)
    for c in (0, 1):
        x[z - n:z, c] = np.interp(pos, np.arange(n), x[z - n:z, c]) * (1 - q ** 6)
    a, r = start["drop1"], int(beat * SR)
    x[a - r:a] *= np.maximum(.03, 1 - np.arange(r) / 1500)[:, None]
    return x


def render(s):
    """Returns (instrumental, {part: stem}, {voice: stem})."""
    total = int((s.length() + 3) * SR)
    beats = {x["kind"]: x["start"] * 16 * STEP for x in s.sections}
    runs = {"jeffy": [], "marvin": []}
    lines = []
    sung = {(who, bar) for who, bar, _, _ in s.lyrics}
    for who, name in (("opp", "jeffy"), ("bf", "marvin")):
        for ph in s.phrases:
            if ph["who"] == who and (who, ph["bar"]) not in sung:
                runs[name] += [dict(t=(ph["bar"] * 16 + t) * STEP, len=ln * STEP, m=E + d, slots=ln, slot=t) for t, ln, d in ph["notes"]]
        runs[name].sort(key=lambda n: n["t"])
        lines += [(who, name, [((bar * 16 + t) * STEP, ln * STEP * .96, E + d) for t, ln, d in notes], " ".join(syl).replace("- ", "")) for w, bar, syl, notes in s.lyrics if w == who]
    with Pool(4) as pool:
        a = pool.map_async(stem, [(k, v, total) for k, v in s.parts.items()], chunksize=1)
        b = pool.map_async(sing, [("jeffy", runs["jeffy"], total, 0), ("marvin", runs["marvin"], total, 0)], chunksize=1)
        c = pool.map_async(lyric, lines, chunksize=1)
        stems, vox = dict(a.get()), dict(b.get())
        for who, i, y in c.get():
            m = min(len(y), total - i)
            vox["jeffy" if who == "opp" else "marvin"][i:i + m] += y[:m, None]
    duck = np.ones(total)
    shape = 1 - np.exp(-np.arange(int(.17 * SR)) / SR * 22)
    for t, _, _, _ in s.parts["kick"]:
        i = int(t * STEP * SR)
        m = min(len(shape), total - i)
        duck[i:i + m] = np.minimum(duck[i:i + m], shape[:m])
    talk = np.convolve(np.abs(vox["jeffy"] + vox["marvin"]).max(1)[::100], np.ones(40) / 40, "same")
    talk = np.interp(np.arange(total), np.arange(len(talk)) * 100, np.clip(talk / (np.percentile(talk, 90) + 1e-9), 0, 1))
    stems["effects"] = atmosphere(s, total, beats)

    def finish(k):
        x = stems[k] * GAIN.get(k, 1)
        if k in DUCKED:
            x = x * (1 - DUCKED[k] * (1 - duck))[:, None]
        if k in ("guitar", "staccato", "violins", "choir", "brass", "pad", "music box"):       # make way for whoever is singing
            x = x * (1 - .42 * talk)[:, None]
        if k in ROOMY:
            x = room(x, 3.2 if k in ("choir", "music box", "violins") else 2.0, ROOMY[k])
        elif k in ("snare", "crash", "effects"):
            x = room(x, 1.1, .2)
        return k, edits(x, s)
    with ThreadPool(4) as pool:
        stems = dict(pool.map(finish, list(stems), chunksize=1))
    raw = flt(sum(stems.values()), "high", 26) * .62
    # bus compression: follows the loudness slowly, evens out the sections without flattening the hits
    e = np.sqrt(np.convolve((raw[::50] ** 2).mean(1), np.ones(160) / 160, "same"))
    gain = np.interp(np.arange(total), np.arange(len(e)) * 50, (1 + (e / .20) ** 2) ** -.17)
    inst = np.tanh(raw * gain[:, None] * 1.35) / np.tanh(1.35)
    # voices: kept as close to the recordings as possible, just leveled, with a little echo and a big room when it's quiet
    hush = np.zeros(total)
    hush[int(beats["quiet"] * SR):int(beats["drop"] * SR)] = 1
    hush[:int(beats["verse"] * SR)] = 1
    hush = np.convolve(hush[::100], np.ones(40) / 40, "same").repeat(100)[:total]
    hush = np.pad(hush, (0, total - len(hush)))[:, None]
    said, done = clips(s, total), {}
    for k, pan in (("jeffy", -.10), ("marvin", .10)):
        x = flt(vox[k], "high", 110)
        level = np.sqrt(np.convolve((x[::50] ** 2).mean(1), np.ones(90) / 90, "same"))
        g = np.interp(np.arange(total), np.arange(len(level)) * 50, (1 + (level / .10) ** 2) ** -.22)
        x = np.tanh(1.5 * x * g[:, None]) / np.tanh(1.5) + said[k]
        echo, e = np.zeros_like(x), int(4 * STEP * SR)
        for r, q in ((1, .13), (2, .06)):
            echo[r * e:] += q * flt(x[:-r * e], "low", 3200)[:, ::(-1) ** r]
        wet = room(x, 2.6, .5, 3800) - x
        done[k] = (room(x + echo, 1.0, .10) + wet * hush * .45) * np.array([1 - pan, 1 + pan]) * 1.4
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
