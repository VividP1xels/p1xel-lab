"""The three songs of Sleepless. Motifs are (16th-slot, length in 16ths, scale degree)."""
from music import Song

# ---- calm, sitcom-ish (Late Feature)
L1 = [(0, 4, 4), (4, 2, 3), (6, 2, 2), (8, 4, 0), (12, 4, 2), (16, 2, 4), (18, 2, 4), (20, 2, 5), (22, 2, 4), (24, 8, 2)]
L2 = [(0, 2, 7), (2, 2, 6), (4, 4, 4), (8, 2, 2), (10, 2, 4), (12, 4, 3), (16, 4, 2), (20, 2, 0), (22, 2, 2), (24, 8, -1)]
L3 = [(0, 2, 0), (2, 2, 2), (4, 2, 4), (6, 2, 7), (8, 6, 6), (14, 2, 4), (16, 2, 2), (18, 2, 4), (20, 4, 6), (24, 4, 4), (28, 4, 2)]
L4 = [(0, 6, 4), (6, 2, 2), (8, 4, 3), (12, 4, 4), (16, 2, 6), (18, 2, 7), (20, 2, 6), (22, 2, 4), (24, 8, 4)]
# ---- one-bar call and response
C1 = [(0, 2, 4), (2, 2, 6), (4, 2, 7), (6, 2, 6), (8, 4, 4), (12, 4, 2)]
C2 = [(0, 2, 2), (2, 2, 4), (4, 2, 6), (6, 2, 4), (8, 2, 2), (10, 2, 0), (12, 4, -1)]
C3 = [(0, 1, 7), (1, 1, 6), (2, 2, 4), (4, 2, 6), (6, 2, 7), (8, 4, 9), (12, 4, 7)]
C4 = [(0, 4, 4), (4, 2, 3), (6, 2, 2), (8, 8, 0)]
# ---- rising build
B1 = [(0, 2, 4), (2, 2, 5), (4, 2, 6), (6, 2, 7), (8, 4, 8), (12, 4, 6)]
B2 = [(0, 2, 5), (2, 2, 6), (4, 2, 7), (6, 2, 8), (8, 4, 9), (12, 4, 7)]
B3 = [(0, 2, 6), (2, 2, 7), (4, 2, 8), (6, 2, 9), (8, 4, 10), (12, 4, 8)]
B4 = [(0, 1, 7), (1, 1, 8), (2, 1, 9), (3, 1, 10), (4, 2, 11), (6, 2, 9), (8, 8, 11)]
# ---- slow, empty-room phrases
K1 = [(0, 8, 4), (8, 8, 2), (16, 12, 0), (28, 4, 2)]
K2 = [(0, 8, 5), (8, 8, 4), (16, 16, 2)]
K3 = [(0, 8, 7), (8, 8, 6), (16, 12, 4), (28, 4, 5)]
K4 = [(0, 8, 4), (8, 4, 6), (12, 4, 7), (16, 16, 4)]
# ---- uneasy verses (Can't Sleep)
V1 = [(0, 2, 4), (2, 2, 4), (4, 4, 7), (8, 2, 6), (10, 2, 4), (12, 4, 5), (16, 2, 4), (18, 2, 2), (20, 4, 4), (24, 8, 0)]
V2 = [(0, 4, 7), (4, 2, 8), (6, 2, 7), (8, 4, 6), (12, 4, 4), (16, 2, 5), (18, 2, 6), (20, 2, 7), (22, 2, 6), (24, 8, 4)]
V3 = [(0, 2, 2), (2, 2, 4), (4, 2, 5), (6, 2, 4), (8, 4, 2), (12, 4, 0), (16, 2, 4), (18, 2, 5), (20, 4, 7), (24, 4, 6), (28, 4, 4)]
V4 = [(0, 6, 8), (6, 2, 7), (8, 4, 6), (12, 2, 4), (14, 2, 6), (16, 4, 7), (20, 4, 4), (24, 8, 7)]
# ---- fast 16ths
D1 = [(0, 2, 7), (2, 1, 7), (3, 1, 8), (4, 2, 7), (6, 2, 4), (8, 2, 6), (10, 1, 6), (11, 1, 7), (12, 4, 4), (16, 2, 7), (18, 2, 8),
      (20, 1, 9), (21, 1, 8), (22, 2, 7), (24, 2, 6), (26, 2, 4), (28, 4, 2)]
D2 = [(0, 1, 4), (1, 1, 5), (2, 1, 6), (3, 1, 7), (4, 4, 8), (8, 2, 7), (10, 2, 8), (12, 2, 9), (14, 2, 8), (16, 4, 7), (20, 1, 6),
      (21, 1, 7), (22, 2, 6), (24, 2, 4), (26, 2, 2), (28, 4, 4)]
D3 = [(0, 2, 8), (2, 2, 7), (4, 2, 8), (6, 2, 9), (8, 1, 9), (9, 1, 8), (10, 2, 7), (12, 4, 6), (16, 2, 4), (18, 1, 6), (19, 1, 7),
      (20, 2, 8), (22, 2, 7), (24, 8, 7)]
D4 = [(0, 4, 9), (4, 2, 8), (6, 2, 7), (8, 1, 8), (9, 1, 7), (10, 1, 6), (11, 1, 4), (12, 4, 2), (16, 2, 4), (18, 2, 7), (20, 2, 6),
      (22, 2, 4), (24, 8, 0)]
# ---- Reflection
W1 = [(0, 2, 4), (2, 2, 3), (4, 2, 4), (6, 2, 7), (8, 2, 6), (10, 2, 4), (12, 4, 3), (16, 2, 2), (18, 2, 3), (20, 2, 4), (22, 2, 2), (24, 4, 0), (28, 4, 1)]
W2 = [(0, 2, 7), (2, 2, 7), (4, 2, 6), (6, 2, 4), (8, 4, 6), (12, 2, 4), (14, 2, 3), (16, 2, 4), (18, 1, 3), (19, 1, 2), (20, 2, 0), (22, 2, 2), (24, 8, 4)]
W3 = [(0, 1, 0), (1, 1, 2), (2, 2, 3), (4, 2, 4), (6, 2, 3), (8, 2, 2), (10, 2, 0), (12, 4, -2), (16, 2, 0), (18, 2, 2), (20, 2, 4), (22, 2, 5), (24, 6, 4), (30, 2, 2)]
W4 = [(0, 4, 9), (4, 2, 7), (6, 2, 6), (8, 2, 7), (10, 2, 4), (12, 4, 6), (16, 1, 4), (17, 1, 6), (18, 2, 7), (20, 2, 9), (22, 2, 7), (24, 8, 7)]
E1 = [(0, 1, 7), (1, 1, 6), (2, 1, 4), (3, 1, 6), (4, 2, 7), (6, 2, 4), (8, 1, 3), (9, 1, 4), (10, 1, 6), (11, 1, 4), (12, 4, 2), (16, 1, 4), (17, 1, 6),
      (18, 1, 7), (19, 1, 9), (20, 2, 7), (22, 2, 6), (24, 1, 4), (25, 1, 3), (26, 2, 2), (28, 4, 0)]
E2 = [(0, 2, 0), (2, 1, 2), (3, 1, 3), (4, 2, 4), (6, 1, 6), (7, 1, 7), (8, 4, 9), (12, 2, 7), (14, 2, 6), (16, 1, 7), (17, 1, 6), (18, 1, 4),
      (19, 1, 3), (20, 2, 4), (22, 2, 6), (24, 2, 4), (26, 2, 3), (28, 4, 4)]
E3 = [(0, 2, 4), (2, 2, 4), (4, 1, 6), (5, 1, 7), (6, 2, 9), (8, 2, 7), (10, 2, 6), (12, 1, 4), (13, 1, 6), (14, 2, 4), (16, 4, 3), (20, 1, 2),
      (21, 1, 3), (22, 2, 4), (24, 2, 6), (26, 2, 4), (28, 4, 2)]
E4 = [(0, 1, 9), (1, 1, 7), (2, 1, 6), (3, 1, 4), (4, 1, 6), (5, 1, 7), (6, 2, 9), (8, 2, 11), (10, 2, 9), (12, 4, 7), (16, 2, 6), (18, 2, 4),
      (20, 1, 3), (21, 1, 4), (22, 2, 6), (24, 8, 7)]


def half(m, second=False):
    """Split a 2-bar motif into a 1-bar motif."""
    return [(s - (16 if second else 0), l, d) for s, l, d in m if (s >= 16) == second]


def late_feature():
    s = Song("Late Feature", "late-feature", 100, 4, 64, seed=1, opp_voice="tv")
    s.section("intro", 4, ["i", "VI", "III", "VII"], 0, drums="none", keys=True, hook=(0, L1), hook_detune=0.0,
              card=["11:02 PM", "Home at last.", "Something good is on TV."])
    a = s.section("verse", 16, ["i", "VI", "III", "VII"], 1, drums="groove", bass="pluck", keys=True)
    s.trade(a["start"], [L1, L2, L3, L4])
    b = s.section("chorus", 8, ["VI", "VII", "i", "i"], 2, drums="groove", bass="drive", arp=True, roll=True, riser=1)
    s.trade(b["start"], [C1, C2, C3, C4], each_bars=1)
    c = s.section("static", 8, ["i", "II", "i", "II"], 0, drums="half", bass="long", keys=True, warble=1.0, dark=True,
                  sfx=[(0, 0, "static"), (4, 2, "static", -0.6)], glitch=True)
    s.trade(c["start"], [K1, K3])
    d = s.section("final", 12, ["i", "VI", "II", "VII"], 3, drums="drop", bass="drive", arp=True, stabs=True, impact=True, warble=0.6)
    s.trade(d["start"], [C3, C1, C2, C4], each_bars=1)
    s.duet(d["start"] + 8, [L3, L4])
    s.section("outro", 2, ["i"], 0, drums="none", keys=True, warble=2.0, tapestop=1.2, sfx=[(1, 2, "click")], tv_off=True)
    return s


def cant_sleep():
    s = Song("Can't Sleep", "cant-sleep", 120, 0, 60, seed=2, opp_voice="shadow")
    s.section("intro", 4, ["i", "VI"], 0, drums="none", pad=False, drone=True, tick=True, hook=(0, V1), hook_detune=0.7,
              sfx=[(2, 1, "knock", -0.7)], card=["1:13 AM", "The movie's over.", "Time to sleep."], dark=True)
    a = s.section("verse", 16, ["i", "VI", "iv", "V"], 1, drums="heart", pad=False, drone=True, tick=True, bass="long",
                  sfx=[(4, 0, "creak", -0.8), (8, 2, "knock", -0.7), (14, 0, "whisper", -0.4)], dark=True)
    s.trade(a["start"], [V1, V2, V3, V4])
    b = s.section("build", 8, ["iv", "V", "i", "i"], 2, drums="groove", bass="pluck", arp=True, drone=True, roll=True, riser=1,
                  sfx=[(3, 2, "knock", -0.7)])
    s.trade(b["start"], [B1, B2, B3, B4], each_bars=1)
    c = s.section("lights out", 8, ["i", "II", "i", "V"], 0, drums="none", pad=False, drone=True, hook=(0, K1), hook_detune=1.0,
                  sfx=[(0, 0, "whisper", -0.5), (3, 0, "creak", -0.8), (6, 0, "whisper", 0.5)], dark=True, lightsout=True)
    s.trade(c["start"], [K2, K4])
    d = s.section("panic", 16, ["i", "VI", "iv", "V"], 3, drums="drop", bass="drive", stabs=True, arp=True, impact=True,
                  sfx=[(8, 0, "knock", -0.7)])
    s.trade(d["start"], [D1, D2, D3, D4])
    s.section("outro", 4, ["i", "i", "VI", "i"], 0, drums="heart", pad=False, drone=True, tick=True,
              sfx=[(3, 0, "knock", -0.7)], dark=True,
              ko=dict(bar=1, card=["1:31 AM", "Something hit you.", "Everything went dark."]))
    return s


def reflection():
    s = Song("Reflection", "reflection", 160, 2, 62, seed=3, opp_voice="doppel", dist=True)
    s.section("intro", 8, ["i", "II"], 0, drums="kick", drums_from=4, pad=False, drone=True, riser=2, stutter=[3, 7],
              card=["3:33 AM", "You wake up in the hallway.", "Someone is standing over you."], dark=True)
    a = s.section("verse", 16, ["i", "VI", "II", "V"], 1, drums="groove", bass="drive", drone=True, stutter=[7, 15])
    s.trade(a["start"], [W1, W2, W3, W4])
    b = s.section("build", 8, ["VI", "VII", "i", "i"], 2, drums="groove", bass="drive", arp=True, roll=True, riser=1)
    s.trade(b["start"], [B1, B2, B3, B4], each_bars=1)
    c = s.section("drop", 16, ["i", "VI", "II", "V"], 3, drums="drop", bass="wobble", stabs=True, arp=True, impact=True,
                  crush=True, stutter=[3, 7, 11, 15], glitch=True)
    s.trade(c["start"], [E1, E2, E3, E4])
    d = s.section("mirror", 8, ["i", "II", "iv", "V"], 0, drums="half", keys=True, drone=True, warble=1.2, dark=True, glitch=True,
                  sfx=[(0, 0, "whisper", 0), (4, 0, "static", 0)])
    s.trade(d["start"], [K3, K4])
    e = s.section("chase", 16, ["i", "VI", "II", "V"], 3, drums="drop", bass="wobble", stabs=True, impact=True, stutter=[3, 7, 11, 15])
    s.trade(e["start"], [half(E3), half(E3, True), half(E1), half(E1, True), half(E4), half(E4, True), half(E2), half(E2, True)], each_bars=1)
    s.section("build2", 4, ["VI", "VII", "V", "V"], 2, drums="groove", bass="drive", roll=True, riser=2)
    f = s.section("finale", 16, ["i", "VI", "II", "V"], 3, drums="drop", bass="wobble", stabs=True, arp=True, impact=True, crush=True,
                  finale=True, glitch=True)
    s.duet(f["start"], [E1, E2, E3, E4, E2, E1, E4, E3])
    s.section("outro", 4, ["i"], 0, drums="none", pad=False, drone=True, tapestop=2.5, dark=True,
              endcard=["6:00 AM", "The sun is up.", "The mirror is empty."])
    return s


SONGS = [late_feature, cant_sleep, reflection]
