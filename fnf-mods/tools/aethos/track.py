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
from multiprocessing.pool import ThreadPool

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

# chords as semitones from E. The verse leans on the tritone (Em, Bb), the drops on Em to Cm.
Em, Bb, C, Cm, F, B7 = (0, 3, 7), (6, 10, 13), (8, 12, 15), (8, 11, 15), (5 - 4, 5, 8), (7, 11, 14, 17)

# melodies: (16th, length, semitones above E4), four bars each
V1 = [(0, 2, 0), (3, 1, 0), (4, 2, 7), (7, 1, 6), (8, 3, 7), (12, 2, 3), (14, 2, 2), (16, 2, 1), (19, 1, 1), (20, 2, 10), (23, 1, 8), (24, 3, 6), (28, 4, 1),
      (32, 2, 0), (35, 1, 0), (36, 2, 8), (39, 1, 7), (40, 3, 8), (44, 2, 12), (46, 2, 11), (48, 2, 11), (50, 2, 7), (52, 2, 5), (54, 2, 2), (56, 6, -1), (62, 1, 2), (63, 1, 5)]
V2 = [(0, 1, 7), (1, 1, 8), (2, 2, 7), (4, 2, 12), (6, 2, 7), (8, 1, 6), (9, 1, 7), (10, 2, 3), (12, 4, 0), (16, 2, 10), (18, 1, 10), (19, 1, 13), (20, 2, 10), (22, 2, 6), (24, 3, 8), (27, 1, 6), (28, 4, 1),
      (32, 1, 8), (33, 1, 7), (34, 2, 8), (36, 2, 12), (38, 2, 15), (40, 3, 12), (44, 2, 8), (46, 2, 3), (48, 2, 7), (50, 2, 11), (52, 2, 14), (54, 2, 17), (56, 3, 14), (59, 1, 11), (60, 4, 7)]
V3 = [(0, 1, 12), (2, 1, 12), (4, 1, 11), (6, 2, 12), (8, 2, 7), (10, 2, 6), (12, 4, 7), (16, 1, 13), (18, 1, 13), (20, 1, 12), (22, 2, 13), (24, 2, 10), (26, 2, 6), (28, 4, 8),
      (32, 1, 15), (34, 1, 15), (36, 1, 14), (38, 2, 15), (40, 2, 12), (42, 2, 8), (44, 2, 7), (46, 2, 8), (48, 3, 11), (51, 3, 8), (54, 2, 7), (56, 2, 5), (58, 2, 2), (60, 4, -1)]
V4 = [(0, 2, 0), (2, 2, 3), (4, 2, 7), (6, 2, 12), (8, 3, 15), (11, 1, 14), (12, 2, 12), (14, 2, 7), (16, 2, 13), (18, 2, 10), (20, 2, 6), (22, 2, 10), (24, 3, 13), (27, 1, 12), (28, 2, 10), (30, 2, 6),
      (32, 2, 8), (34, 2, 12), (36, 2, 15), (38, 2, 12), (40, 2, 15), (42, 2, 12), (44, 2, 8), (46, 2, 7), (48, 2, 5), (50, 2, 7), (52, 2, 11), (54, 2, 14), (56, 8, 17)]
# the hook: big leaps that fall back by half steps
D1 = [(0, 3, 12), (3, 3, 7), (6, 2, 8), (8, 3, 7), (11, 1, 3), (12, 2, 6), (14, 2, 7), (16, 3, 15), (19, 3, 11), (22, 2, 12), (24, 3, 11), (27, 1, 8), (28, 2, 7), (30, 2, 8),
      (32, 3, 13), (35, 3, 8), (38, 2, 12), (40, 3, 13), (43, 1, 12), (44, 2, 8), (46, 2, 5), (48, 2, 11), (50, 1, 11), (51, 1, 14), (52, 2, 11), (54, 2, 7), (56, 2, 5), (58, 2, 6), (60, 4, 7)]
D2 = [(0, 1, 0), (1, 1, 3), (2, 1, 7), (3, 1, 12), (4, 2, 15), (6, 2, 12), (8, 1, 7), (9, 1, 6), (10, 1, 7), (11, 1, 3), (12, 2, 7), (14, 2, 12),
      (16, 1, 8), (17, 1, 11), (18, 1, 15), (19, 1, 11), (20, 2, 8), (22, 2, 3), (24, 1, 8), (25, 1, 7), (26, 1, 8), (27, 1, 11), (28, 2, 15), (30, 2, 14),
      (32, 1, 13), (33, 1, 12), (34, 2, 13), (36, 1, 8), (37, 1, 7), (38, 2, 8), (40, 2, 5), (42, 2, 8), (44, 2, 13), (46, 2, 17),
      (48, 2, 14), (50, 1, 14), (51, 1, 12), (52, 2, 11), (54, 1, 7), (55, 1, 5), (56, 1, 2), (57, 1, 5), (58, 1, 7), (59, 1, 11), (60, 4, 14)]
D3 = [(0, 2, 7), (2, 1, 7), (3, 1, 7), (4, 2, 12), (6, 1, 12), (7, 1, 12), (8, 2, 15), (10, 1, 15), (11, 1, 14), (12, 2, 12), (14, 2, 7),
      (16, 2, 11), (18, 1, 11), (19, 1, 11), (20, 2, 15), (22, 1, 15), (23, 1, 15), (24, 2, 18), (26, 1, 15), (27, 1, 14), (28, 2, 15), (30, 2, 11),
      (32, 2, 13), (34, 1, 13), (35, 1, 13), (36, 2, 17), (38, 1, 17), (39, 1, 15), (40, 2, 13), (42, 2, 8), (44, 2, 12), (46, 2, 13), (48, 2, 14), (50, 2, 11), (52, 2, 17), (54, 2, 14), (56, 8, 11)]
D4 = [(0, 1, 12), (1, 1, 11), (2, 1, 12), (4, 1, 12), (5, 1, 11), (6, 1, 12), (8, 2, 7), (10, 2, 8), (12, 1, 7), (13, 1, 6), (14, 2, 7),
      (16, 1, 15), (17, 1, 14), (18, 1, 15), (20, 1, 15), (21, 1, 14), (22, 1, 15), (24, 2, 11), (26, 2, 12), (28, 1, 11), (29, 1, 10), (30, 2, 11),
      (32, 1, 13), (33, 1, 12), (34, 1, 13), (36, 1, 17), (37, 1, 16), (38, 1, 17), (40, 2, 13), (42, 2, 8), (44, 2, 5), (46, 2, 8), (48, 2, 7), (50, 2, 11), (52, 2, 14), (54, 2, 11), (56, 2, 17), (58, 2, 14), (60, 4, 19)]
Q = [(0, 6, 7), (6, 2, 6), (8, 8, 7), (16, 6, 6), (22, 2, 5), (24, 8, 1), (32, 6, 3), (38, 2, 2), (40, 8, 0), (48, 14, -1)]
Q2 = [(0, 6, 12), (6, 2, 11), (8, 8, 7), (16, 6, 10), (22, 2, 8), (24, 8, 6), (32, 6, 8), (38, 2, 7), (40, 8, 3), (48, 14, 2)]
SL = [(0, 6, 12), (6, 2, 11), (8, 6, 7), (14, 2, 6), (16, 6, 15), (22, 2, 14), (24, 6, 11), (30, 2, 8), (32, 4, 13), (36, 4, 12), (40, 4, 8), (44, 4, 5), (48, 2, 7), (50, 2, 11), (52, 4, 14), (56, 8, 17)]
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

    def chord_part(self, part, t, length, chord, low=60, vel=.7):
        for c in chord:
            self.add(part, t, length, low + (E + c - low) % 12, vel)


# chopped-up break beats, one bar each: kicks, snares, ghost snares
BREAKS = [((0, 2, 10, 11), (4, 12), (7, 9, 15)), ((0, 3, 10, 13), (4, 12), (7, 9, 14)), ((0, 2, 6, 11), (4, 12), (9, 10, 15)),
          ((0, 2, 8, 9), (4, 7, 12, 14), (6, 10, 15)), ((0, 5, 10), (4, 12), (2, 7, 9, 15)), ((0, 1, 6, 10), (4, 11, 12), (7, 9)),
          ((0, 3, 6, 10), (4, 12), (7, 14, 15)), ((0, 2, 8), (4, 6, 7, 10, 12, 13, 14, 15), ())]


def make(title="Test Song", folder="song-one"):
    s = Track(title, folder)
    P1, P2 = [Em, Bb, C, B7], [Em, Cm, F, B7]
    at = {}
    for kind, n, prog in (("intro", 8, P1), ("verse", 16, P1), ("grin", 8, P2), ("drop1", 16, P2), ("quiet", 12, P1), ("drop", 33, P2), ("outro", 5, P1)):
        at[kind] = s.bar
        s.section(kind, n, prog, 1)

    def lift(kind, i):                                          # the last part climbs: up one key, then two more
        return 0 if kind != "drop" else 1 if i < 24 else 3

    # ---- voices
    def phrase(who, m, kind, i, up=0, **kw):
        s.sing(who, [(t, ln, d + lift(kind, i) + up) for t, ln, d in m], at[kind] + i, **kw)
    for i, (who, m) in enumerate((("opp", V1), ("bf", V2), ("opp", V3), ("bf", V4))):
        phrase(who, m, "verse", 4 * i)
    for i in range(8):                                          # one bar each, then half a bar each
        m = bars((D1, D4)[i // 4], i % 4)
        if i < 6:
            phrase("opp" if i % 2 == 0 else "bf", m, "grin", i)
        else:
            phrase("opp", [x for x in m if x[0] < 8], "grin", i)
            phrase("bf", [x for x in m if x[0] >= 8], "grin", i)
    for i, (who, m) in enumerate((("opp", D1), ("bf", D2), ("opp", D3), ("bf", D1))):
        phrase(who, m, "drop1", 4 * i)
    phrase("opp", Q, "quiet", 0)
    phrase("bf", Q2, "quiet", 4)
    for i, (who, m) in enumerate((("opp", D2), ("bf", D4), ("opp", D4), ("bf", D3))):
        phrase(who, m, "drop", 4 * i)
    phrase("opp", SL, "drop", 16)
    phrase("bf", SL, "drop", 20)
    for i, m in enumerate((D1, D2)):                            # both at once
        phrase("bf", m, "drop", 24 + 4 * i)
        phrase("opp", under(m), "drop", 24 + 4 * i, harmony=True)
    phrase("bf", [(0, 12, 0)], "drop", 32)
    phrase("opp", [(0, 12, 0)], "drop", 32, harmony=True)

    # ---- instruments
    rng = np.random.default_rng(5)
    lull = [(0, 6, 12), (6, 2, 7), (8, 6, 8), (14, 2, 7), (16, 6, 13), (22, 2, 10), (24, 8, 6), (32, 6, 15), (38, 2, 12), (40, 6, 8), (46, 2, 7), (48, 6, 11), (54, 2, 8), (56, 8, 7)]
    for x in s.sections:
        kind, first = x["kind"], x["start"]
        for i in range(x["bars"]):
            b, up = (first + i) * 16, lift(kind, i)
            ch = tuple(c + up for c in x["chords"][i])
            root = 28 + (ch[0] - 0) % 12                         # E1 to D#2
            last, end, scare = i == x["bars"] - 1, kind == "drop" and i == 32, kind == "quiet" and i == 11
            slam, final = kind == "drop" and 16 <= i < 24, kind == "drop" and i >= 24
            if scare:
                continue
            if kind in ("intro", "outro"):
                for st, ln, note in bars(lull, i % 4):          # a wind-up toy that can't quite keep time
                    s.add("music box", b + st + float(rng.uniform(0, .5)) + (i * .12 if kind == "outro" else 0), ln, E + 12 + note, .55)
                s.add("organ", b, 16, root + 12, .5)
                if i % 2 == 0:
                    s.add("sub", b, 30, root, .8)
                if kind == "intro" and i >= 2:
                    s.chord_part("tremolo", b, 16, ch, 60, .25 + .09 * i)
                if kind == "intro" and i >= 4:
                    for k in (0, 3, 8, 11):
                        s.add("heart", b + k, 2, 36, .9 if k in (0, 8) else .55)
                    for k in range(0, 16, 2):
                        s.add("low strings", b + k, 1.1, root + 12 + (0, 0, 1, 0, 0, 6, 0, 1)[k // 2], .5 + .06 * (i - 4))
                if kind == "intro" and last:
                    for k in range(16):
                        s.add("timpani", b + k, 1, 40, .25 + k * .045)
                if kind == "outro" and i == 0:
                    s.add("tubular bell", b, 16, 52, .9)
                    s.add("crash", b, 8, 49, .8)
                continue
            if end:
                s.chord_part("hit", b, 4, ch, 60, 1)
                s.add("reese", b, 15, root, 1)
                s.add("sub", b, 15, root, 1)
                s.chord_part("organ", b, 15, ch, 55, 1)
                s.add("kick", b, 2, 36, 1)
                s.add("crash", b, 8, 49, 1)
                s.add("tubular bell", b, 16, 55, 1)
                continue
            if kind == "quiet":
                s.chord_part("choir", b, 16, ch, 55, .45)
                s.add("sub", b, 15, root, .7)
                for k, n in enumerate((0, 1, 2, 1, 0, 2, 1, 2)):
                    s.add("piano", b + 2 * k + float(rng.uniform(0, .15)), 3, E + 12 + ch[n], .34 + .1 * (k == 0))
                for k, v in ((0, .9), (3, .5)):
                    s.add("heart", b + k, 2, 36, v)
                if i % 2 == 0:
                    s.add("tubular bell", b, 16, root + 24, .5)
                if i >= 8:                                       # the climb
                    s.chord_part("tremolo", b, 16, ch, 64 + 4 * (i - 8), .5 + .2 * (i - 8))
                    for k in range(0, 16, (4, 2, 1)[i - 8]):
                        s.add("snare", b + k, 1, 38, .3 + .2 * (i - 8) + k * .015)
                        s.add("timpani", b + k, 1, 40, .5 + .2 * (i - 8))
                continue
            # ---- full band
            heavy = kind in ("drop1", "drop")
            j = i % 8
            if i % 4 == 0:
                s.add("crash", b, 8, 49, .9)
            creep = kind == "verse" and i < 8                    # first half of the verse walks at half speed
            if creep or slam:
                ks, sn, gh = ((0, 7, 10), (8,), (3, 11, 14)) if creep else (((0, 3, 6, 11), (8,), (14, 15)), ((0, 1, 5, 6, 11), (8, 15), (13,)))[i % 2]
                if i % 4 == 3:
                    sn, gh = (8, 11, 12, 14, 15), (13,)
            else:
                ks, sn, gh = BREAKS[j if heavy else (0, 4, 1, 2, 0, 4, 6, 7)[j]]
            if final and i % 2:
                ks = tuple(sorted({*ks, 8, 9, 10, 11}))
            for k in ks:
                s.add("kick", b + k, 1, 36, 1 if k % 8 == 0 else .85)
            for k in sn:
                s.add("snare", b + k, 1, 38, 1 if k in (4, 8, 12) else .7)
            for k in gh:
                s.add("snare", b + k, 1, 38, float(rng.uniform(.2, .34)))
            for k in range(0, 16, 2 if creep or slam else 1):
                op = k % 4 == 2
                s.add("open hat" if op and heavy else "hat", b + k, 1, 46 if op and heavy else 42, (.8 if op else .45 if k % 2 == 0 else .28) + float(rng.uniform(0, .12)))
            if heavy and not slam:
                for k in (0, 4, 8, 12):
                    s.add("ride", b + k, 1, 51, .6)
            # bass
            if creep:
                fig = ((0, 5, 0), (7, 1, 0), (8, 2, 12), (10, 5, 1 if i % 4 == 3 else 0))
            elif slam:
                fig = ((0, 2.6, 0), (3, 2.6, 0), (6, 1.8, 12), (8, 3, 0), (11, 2, 1), (13, 1, 0), (14, 1.8, 6))
            else:
                fig = (((0, 2.7, 0), (3, 2.7, 0), (6, 1.8, 12), (8, 1.8, 0), (10, 1.8, 0), (12, 1.8, 12), (14, .9, 7), (15, .9, 6)),
                       ((0, 1.8, 0), (2, .9, 12), (3, 2.7, 0), (6, 1.8, 0), (8, .9, 12), (9, .9, 0), (10, 1.8, 7), (12, 1.8, 0), (14, 1.8, 1)))[i % 2]
            for k, ln, o in fig:
                s.add("reese", b + k, ln, root + o, .95 if k == 0 else .82)
                if o != 12:
                    s.add("sub", b + k, ln, root + o, .9)
            if (slam or (heavy and i % 4 == 3)):                 # the monster answers
                for k, ln, o in ((8, 1.8, 0), (10, .9, 12), (11, .9, 0), (12, 1.8, 6), (14, 1.8, 1)) if not slam else ((0, 2.8, 0), (3, 2.8, 1), (6, 1.8, 12), (8, 2.8, 0), (11, 1.8, 6), (13, 2.8, 0)):
                    s.add("growl", b + k, ln, root + 12 + o, .9)
            # harmony
            if creep:
                for k, n in ((0, 0), (3, 2), (6, 1), (8, 2), (11, 1), (14, 0)):
                    s.add("pizzicato", b + k, 1, E + ch[n] + (12 if k == 6 else 0), .7)
                s.add("organ", b, 15, root + 24, .45)
                s.chord_part("choir", b, 16, ch, 52, .28 + .03 * i)
                if i % 4 == 3:
                    s.chord_part("tremolo", b + 8, 8, ch, 67, .7)
            else:
                # organ toccata: chord tones around a grinding half-step neighbour
                run = [ch[0], ch[1], ch[2], ch[0] + 12, ch[2], ch[1], ch[0] - 1, ch[1]] * 2
                if kind != "grin" and not slam:
                    for k, n in enumerate(run):
                        s.add("organ", b + k, .9, 64 + (n - 0) % 24 if n >= 0 else E + n, .62 if k % 4 else .85)
                if kind == "grin":
                    for k in range(0, 16, 2):
                        s.chord_part("staccato", b + k, 1.2, ch, 60 + 2 * (i // 2), .5 + .05 * i)
                    s.chord_part("tremolo", b, 16, ch, 60 + 2 * i, .3 + .07 * i)
                hits = (0, 3, 6, 8, 11, 14) if not slam else (0, 3, 6, 11)
                if kind != "verse":
                    for k in hits:
                        s.chord_part("saws", b + k, 2.4 if k in (0, 3, 8, 11) else 1.6, ch, 57, .8)
                for k in hits:
                    for n in (0, 7, 12):
                        s.add("guitar", b + k, 1.5 if k % 8 else 2.6, root + 12 + n, .85)
                s.chord_part("choir", b, 16, ch, 64 if heavy else 55, .8 if heavy else .5)
                if heavy:
                    s.chord_part("staccato", b, 1.2, ch, 72, .8)
                    for k, n in enumerate((2, 1, 2, 0, 2, 1, 0, 1)):
                        s.add("staccato", b + 2 * k, 1.2, 72 + (E + ch[n] - 72) % 12, .6)
                    if i % 2 == 0:
                        s.chord_part("hit", b, 3, ch, 60, .8)
                        hi = [72 + (E + c - 72) % 12 for c in ch]
                        nx = tuple(c + up for c in x["chords"][min(i + 1, x["bars"] - 1)])
                        s.add("theremin", b, 14, max(hi) + 12, .8)
                        s.add("theremin", b + 14, 2, max(hi) + 11, .7)
                        s.add("theremin", b + 16, 15, 84 + (E + nx[1] - 84) % 12, .8)
                    if i % 4 == 0:
                        s.add("tubular bell", b, 12, root + 24, .8)
                    if i % 8 == 7:
                        for k in range(8, 16):
                            s.add("timpani", b + k, 1, root + 12, .4 + k * .035)
    return s


# ------------------------------------------------------------------ sound
PROGRAMS = {"choir": 52, "low strings": 43, "piano": 1, "music box": 10, "tubular bell": 14, "guitar": 30, "hit": 55, "organ": 19, "tremolo": 44, "pizzicato": 45,
            "staccato": 48, "timpani": 47}
DRUMS = {"kick": 36, "snare": 38, "hat": 42, "open hat": 46, "crash": 49, "ride": 51, "heart": 36}
SYNTHS = ("kick", "heart", "reese", "sub", "growl", "saws", "theremin")
GAIN = {"choir": .36, "low strings": .42, "piano": .34, "music box": .34, "tubular bell": .32, "guitar": .44, "hit": .46, "organ": .36, "tremolo": .34, "pizzicato": .42,
        "staccato": .36, "timpani": .38, "kick": .74, "snare": .60, "hat": .15, "open hat": .19, "crash": .30, "ride": .12, "heart": .7, "reese": .50, "sub": .32,
        "growl": .60, "saws": .42, "theremin": .11}
DUCKED = {"reese": .7, "sub": .85, "choir": .5, "tremolo": .4, "guitar": .5, "organ": .45, "saws": .7, "growl": .4, "theremin": .4, "staccato": .3}
ROOMY = {"choir": .5, "tremolo": .5, "tubular bell": .6, "music box": .7, "hit": .4, "low strings": .4, "organ": .55, "theremin": .7, "pizzicato": .45, "timpani": .4, "staccato": .35}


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
    with tempfile.TemporaryDirectory() as d:
        midi_file({name: notes}, d + "/a.mid")
        subprocess.run(["fluidsynth", "-niq", "-R", "0", "-C", "0", "-g", "0.8", "-r", str(SR), "-F", d + "/a.wav", SF, d + "/a.mid"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        x = read_wav(d + "/a.wav")
    out = np.zeros((total, 2))
    out[:min(total, len(x))] = x[:total]
    return name, out


def vowel(x, n, rate, phase=0.):
    """A mouth opening and closing: blends three band-passed copies with an LFO."""
    w = .5 + .5 * np.sin(2 * np.pi * rate * np.arange(n) / SR + phase)
    lo, mid, hi = (flt(x, "band", f) for f in ([180, 700], [650, 1500], [1400, 3600]))
    return lo * (1.1 - w) + mid * (1 - np.abs(2 * w - 1)) * 1.5 + hi * w * 1.2


def one(name, k, ln, rng):
    """One synthesized note (mono, or stereo for the wide ones)."""
    n = int((ln * STEP + {"kick": 0, "theremin": .25}.get(name, .03)) * SR)
    if name == "kick":
        n = int(.3 * SR)
    if name == "heart":
        n = int(.4 * SR)
    x, f = np.arange(n) / SR, 440 * 2 ** ((k - 69) / 12)
    if name == "kick":
        y = np.tanh(3.2 * np.sin(2 * np.pi * np.cumsum(46 + 230 * np.exp(-x * 46)) / SR) * np.exp(-x * 9.5)) + .5 * flt(rng.normal(size=n), "high", 2500) * np.exp(-x * 260)
    elif name == "heart":
        y = np.sin(2 * np.pi * np.cumsum(42 + 40 * np.exp(-x * 30)) / SR) * np.exp(-x * 12)
    elif name == "sub":
        y = np.tanh(1.5 * np.sin(2 * np.pi * f * x))
    elif name == "reese":                                       # detuned saws grinding against each other, in stereo
        y = np.zeros((n, 2))
        for c in (0, 1):
            w = sum(2 * ((x * f * 2 ** (dt / 1200) + ph) % 1) - 1 for dt, ph in zip((-24, -9, 0, 11, 23), rng.uniform(0, 1, 5))) / 3
            sweep = .5 + .5 * np.sin(2 * np.pi * (1.4 + .3 * c) * x + c)
            w = flt(w, "low", 480) * 1.3 + flt(w, "band", [480, 1500]) * sweep * 1.1 + flt(w, "band", [1500, 5000]) * np.exp(-x * 7) * .8
            y[:, c] = flt(np.tanh(3.5 * w), "high", 75)
    elif name == "growl":
        m = np.sin(2 * np.pi * f * .5 * x)
        w = np.tanh(5 * np.sin(2 * np.pi * f * x + (2.5 + 2 * np.sin(2 * np.pi * 11.67 * x)) * m)) + .5 * (2 * ((x * f) % 1) - 1)
        y = np.tanh(2.6 * vowel(w, n, BPM / 60 * (2 if ln > 1.5 else 4), -1.2))
    elif name == "saws":
        y = np.zeros((n, 2))
        for c in (0, 1):
            y[:, c] = sum(2 * ((x * f * 2 ** (dt / 1200) + ph) % 1) - 1 for dt, ph in zip(rng.uniform(-19, 19, 7), rng.uniform(0, 1, 7)))
        y = flt(y, "high", 260) * (.35 + .65 * np.exp(-x * 7))[:, None]
    else:                                                       # theremin: a voice-like wail that slides into its note
        bend = -1.5 * np.exp(-x * 9) + .28 * np.sin(2 * np.pi * 5.7 * x) * np.minimum(1, x * 2.5)
        ph = 2 * np.pi * np.cumsum(f * 2 ** (bend / 12)) / SR
        y = (np.sin(ph) + .35 * np.sin(2 * ph) + .12 * np.sin(3 * ph)) * np.minimum(1, x * 9)
    r = min(n, int((.2 if name == "theremin" else .012) * SR))
    y = y if y.ndim == 2 else np.stack([y, y], 1)
    y[-r:] *= np.linspace(1, 0, r)[:, None]
    y[:60] *= np.linspace(0, 1, 60)[:, None]
    return y


def synth(name, notes, total):
    out, cache, rng = np.zeros((total, 2)), {}, np.random.default_rng(1)
    for t, ln, k, vel in notes:
        key = (k, round(ln, 2)) if name not in ("kick", "heart") else 0
        if key not in cache:
            cache[key] = one(name, k, ln, rng)
        y = cache[key]
        i = int(t * STEP * SR)
        m = min(len(y), total - i)
        out[i:i + m] += y[:m] * vel
    return name, out


def drum_layer(job):
    """Soundfont drums with a synthetic crack, body and dirt on top."""
    name, x = soundfont(job)
    if name == "snare":
        total = job[2]
        rng = np.random.default_rng(3)
        n = int(.2 * SR)
        q = np.arange(n) / SR
        snap = np.stack([flt(rng.normal(size=n), "high", 1400) * np.exp(-q * 26) for _ in (0, 1)], 1) * .55
        snap += (np.sin(2 * np.pi * np.cumsum(185 + 160 * np.exp(-q * 60)) / SR) * np.exp(-q * 22))[:, None]
        layer = np.zeros((total, 2))
        for t, _, _, v in job[1]:
            i = int(t * STEP * SR)
            m = min(n, total - i)
            layer[i:i + m] += snap[:m] * v ** 1.5
        x = np.tanh(2.2 * (flt(x / (np.abs(x).max() + 1e-9), "high", 140) + layer))
    if name in ("hat", "open hat", "ride"):
        x = flt(x, "high", 5500)
    return name, x


def stem(job):
    name, notes, total = job
    if name in SYNTHS:
        name, x = synth(name, notes, total)
    elif name in DRUMS:
        name, x = drum_layer(job)
    else:
        name, x = soundfont(job)
    if name == "guitar":
        x = flt(flt(np.tanh(6 * flt(x, "high", 120)), "low", 4800), "high", 110)
        x = np.stack([x[:, 0], np.roll(x[:, 1], 620)], 1)       # wide
    elif name == "organ":
        x = np.tanh(2.2 * x / (np.abs(x).max() + 1e-9))          # a cracked, overdriven church
    elif name in ("choir", "tremolo", "staccato"):
        x = flt(x, "high", 200)
    elif name == "music box":
        wob = np.arange(total) + 60 * np.sin(2 * np.pi * .6 * np.arange(total) / SR) + 9 * np.sin(2 * np.pi * 5.1 * np.arange(total) / SR)
        x = np.stack([np.interp(wob, np.arange(total), x[:, c]) for c in (0, 1)], 1)       # worn-out tape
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
        bend = .8 * jump * np.exp(-q * 55) if tied else -1.6 * np.exp(-q * 38)        # slide from the last note, or scoop up
        if n["slots"] >= 3:
            bend = bend + .42 * np.sin(2 * np.pi * 6.1 * q) * np.clip((q - .11) * 7, 0, 1)
        if n["slots"] >= 8:                                     # long notes sink at the end
            bend = bend - 1.1 * np.clip((q - q[-1] + .28) / .28, 0, 1) ** 2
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

    for name, last in (("intro", 8), ("quiet", 11), ("outro", 5)):
        for i in range(0, last, 2):                             # slow breathing, close to the ear
            n = int(1.9 * bar * SR)
            q = np.arange(n) / n
            air = flt(rng.normal(size=n), "band", [500, 1500]) * np.sin(np.pi * np.minimum(1, q * 2.2)) ** 2
            air += flt(rng.normal(size=n), "band", [300, 900]) * np.sin(np.pi * np.clip(q * 2.2 - 1.15, 0, 1)) ** 2 * 1.2
            put(beats[name] + i * bar, air, .5 if i % 4 else -.5, .07)
    put(beats["intro"] + 1.5 * bar, music.creak(1.6), -.7, .5)
    put(beats["intro"] + 5.2 * bar, music.creak(1.1), .8, .4)
    put(beats["quiet"] + 3.5 * bar, music.knock(), .7, .6)
    put(beats["quiet"] + 7.5 * bar, music.knock(), -.7, .8)
    put(beats["quiet"] + 6 * bar, music.whisper(1.8), .6, .5)
    put(beats["outro"] + 3 * bar, music.creak(1.6), .5, .5)
    # strings sliding up out of tune into each big moment, over rising noise
    for name, n_bars, g in (("verse", 2, .5), ("grin", 1, .5), ("drop1", 2, .9), ("scare", 3, 1.1)):
        t1 = beats["drop"] - bar if name == "scare" else beats[name]
        n = int(n_bars * bar * SR)
        q = np.arange(n) / n
        swarm = np.zeros((n, 2))
        for v in range(14):
            f0, f1 = rng.uniform(180, 420), rng.uniform(700, 1900)
            ph = np.cumsum(f0 * (f1 / f0) ** (q ** 1.6) * (1 + .012 * np.sin(2 * np.pi * rng.uniform(4, 8) * q * n_bars * bar))) / SR
            swarm[:, v % 2] += 2 * (ph % 1) - 1
        swarm = flt(swarm, "band", [300, 4500]) * (q ** 2.2)[:, None] * .035
        swarm += flt(rng.normal(size=(n, 2)), "high", 1500) * (q ** 2.6)[:, None] * .10
        put(t1 - n_bars * bar, swarm, 0, g)
    for name in ("verse", "drop1", "drop", "outro"):            # low impact
        n = int(2.2 * SR)
        q = np.arange(n) / SR
        put(beats[name], np.tanh(2.4 * np.sin(2 * np.pi * np.cumsum(33 + 75 * np.exp(-q * 7)) / SR)) * np.exp(-q * 2.2), 0, .5)
    n = int(bar * SR)                                           # the scare
    q = np.arange(n) / SR
    scream = sum(np.sin(2 * np.pi * np.cumsum(f * (1 + .02 * np.sin(2 * np.pi * (11 + k) * q) + .10 * q)) / SR) for k, f in enumerate((932, 988, 1047, 1319, 1397, 1976)))
    put(beats["drop"] - bar, np.tanh(.8 * scream + .8 * flt(rng.normal(size=n), "band", [700, 5000])) * np.minimum(1, q * 200) * np.minimum(1, (q[-1] - q) * 30), 0, .5)
    return fx


def edits(x, s):
    """Cuts made to the whole band: stutters before phrases turn, silence before a drop, a tape stop into the quiet part."""
    x = x.copy()
    beat = 4 * STEP
    for kind, every in (("verse", 8), ("drop1", 8), ("drop", 8)):
        k = next(q for q in s.sections if q["kind"] == kind)
        for i in range(every, min(k["bars"], 33), every):
            a, c = int((k["start"] + i) * 4 * beat * SR - beat * SR), int(beat / 4 * SR)
            cut = x[a:a + c].copy()
            r = 120
            cut[:r] *= np.linspace(0, 1, r)[:, None]
            cut[-r:] *= np.linspace(1, 0, r)[:, None]
            half = cut[:c // 2].copy()
            half[-r:] *= np.linspace(1, 0, r)[:, None]
            x[a:a + 2 * c] = np.concatenate([cut, cut])
            x[a + 2 * c:a + 2 * c + 4 * (c // 2)] = np.concatenate([half] * 4)
    start = {q["kind"]: int(q["start"] * 4 * beat * SR) for q in s.sections}
    z, n = start["quiet"], int(beat * SR)                       # tape stop
    q = np.arange(n) / n
    pos = np.cumsum((1 - q) ** 1.2)
    for c in (0, 1):
        x[z - n:z, c] = np.interp(pos, np.arange(n), x[z - n:z, c]) * (1 - q ** 6)
    a = start["drop1"]
    x[a - int(beat * .5 * SR):a] *= .04                         # a held breath
    return x


def render(s):
    """Returns (instrumental, {part: stem}, {voice: stem})."""
    total = int((s.length() + 3) * SR)
    beats = {x["kind"]: x["start"] * 16 * STEP for x in s.sections}
    opp, bf = s.note_list("opp"), s.note_list("bf")
    with Pool(4) as pool:
        a = pool.map_async(stem, [(k, v, total) for k, v in s.parts.items()], chunksize=1)
        b = pool.map_async(sing, [("jeffy", opp, total, 0), ("jeffy", opp, total, -12), ("marvin", bf, total, 0), ("marvin_fx", bf, total, 0)], chunksize=1)
        stems, vox = dict(a.get()), dict(b.get())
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
        if k in ("saws", "guitar", "organ", "staccato", "growl", "choir"):       # make way for whoever is singing
            x = x * (1 - .35 * talk)[:, None]
        if k in ROOMY:
            x = room(x, 3.2 if k in ("organ", "choir", "music box", "theremin") else 2.2, ROOMY[k])
        elif k in ("snare", "piano", "crash", "effects"):
            x = room(x, 1.1, .2)
        return k, edits(x, s)
    with ThreadPool(4) as pool:
        stems = dict(pool.map(finish, list(stems), chunksize=1))
    raw = flt(sum(stems.values()), "high", 26) * .62
    # bus compression: follows the loudness slowly, evens out the sections without flattening the hits
    e = np.sqrt(np.convolve((raw[::50] ** 2).mean(1), np.ones(160) / 160, "same"))
    gain = np.interp(np.arange(total), np.arange(len(e)) * 50, (1 + (e / .20) ** 2) ** -.17)
    inst = np.tanh(raw * gain[:, None] * 1.35) / np.tanh(1.35)
    # voices: clean in the verse, a demon an octave down and the gritty bank in the heavy parts
    wild = np.zeros(total)
    for x in s.sections:
        if x["kind"] in ("drop1", "drop"):
            wild[int(x["start"] * 16 * STEP * SR):int((x["start"] + x["bars"]) * 16 * STEP * SR)] = 1 if x["kind"] == "drop" else .6
    wild = np.convolve(wild[::100], np.ones(20) / 20, "same").repeat(100)[:total]
    wild = np.pad(wild, (0, total - len(wild)))[:, None]
    low = np.tanh(4 * flt(vox["jeffy-12"], "low", 2400))
    j = vox["jeffy"] + low * (.10 + .24 * wild)
    grit = np.stack([vox["marvin_fx"][:, 0], np.roll(vox["marvin_fx"][:, 1], 530)], 1)
    m = vox["marvin"] + grit * .55 * wild
    hush = np.zeros(total)
    hush[int(beats["quiet"] * SR):int(beats["drop"] * SR)] = 1
    done = {}
    for k, x, pan in (("jeffy", j, -.12), ("marvin", m, .12)):
        x = flt(x, "high", 130)
        x = np.tanh(1.7 * x) / np.tanh(1.7)
        echo, e = np.zeros_like(x), int(3 * STEP * SR)
        for r, g in ((1, .20), (2, .10), (3, .05)):             # dotted echoes bouncing left and right
            echo[r * e:] += g * flt(x[:-r * e], "low", 3600 - 700 * r)[:, ::(-1) ** r]
        wet = room(x, 3.0, .75, 3800) - x
        done[k] = (room(x + echo, 1.2, .14) + wet * (hush * .42)[:, None]) * (1 - .32 * hush)[:, None] * np.array([1 - pan, 1 + pan]) * .8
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
