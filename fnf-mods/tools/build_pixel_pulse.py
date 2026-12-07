#!/usr/bin/env python3
"""Builds the "Pixel Pulse" mod for Codename Engine.

Everything (art, music, vocals and charts) is generated from code, so the mod
has no borrowed assets except Boyfriend and Girlfriend, which ship with the
engine. The charts come from the same note list that sings the vocals, so every
arrow lines up with a sung note.

Needs: Python 3, numpy, Pillow, ffmpeg (with libvorbis).
Run:   python3 fnf-mods/tools/build_pixel_pulse.py
Out:   fnf-mods/PixelPulse/   (copy this folder into Codename Engine's mods/)
"""
import json
import os
import random
import shutil
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.join(os.path.dirname(HERE), "PixelPulse")
SONG = "pixel-pulse"
CHAR = "pix"
STAGE = "pixel-lab"

BPM = 150
SPB = 60.0 / BPM          # seconds per beat
EIGHTH = SPB / 2
SR = 44100

random.seed(1337)
np.random.seed(1337)


def p(*parts):
    path = os.path.join(MOD, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


# --------------------------------------------------------------------------
# Song structure
# --------------------------------------------------------------------------
# A minor. Chord per bar: Am F C G (MIDI roots).
PROG = [57, 53, 48, 55]
CHORD_TONES = {57: [57, 60, 64], 53: [53, 57, 60], 48: [48, 52, 55], 55: [55, 59, 62]}
SCALE = [57, 59, 60, 62, 64, 65, 67, 69, 71, 72, 74, 76]  # A minor, A3..E5

INTRO_BARS = 4
ROUNDS = 8            # each round: opponent 2 bars, then player 2 bars
FINALE_BARS = 4       # both sing together
OUTRO_BARS = 2
TOTAL_BARS = INTRO_BARS + ROUNDS * 4 + FINALE_BARS + OUTRO_BARS

# Rhythm patterns for a 2-bar phrase, in 8th-note slots (16 slots):
# (start_slot, length_in_slots)
RHYTHMS = [
    [(0, 1), (1, 1), (2, 2), (4, 1), (5, 1), (6, 2), (8, 1), (9, 1), (10, 1), (11, 1), (12, 4)],
    [(0, 2), (2, 1), (3, 1), (4, 2), (6, 2), (8, 1), (9, 1), (10, 2), (12, 2), (14, 2)],
    [(0, 1), (2, 1), (3, 1), (4, 1), (6, 2), (8, 1), (10, 1), (11, 1), (12, 1), (13, 3)],
    [(0, 3), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (8, 4), (12, 1), (13, 1), (14, 2)],
]


def bar_root(bar):
    return PROG[bar % 4]


def make_phrase(start_bar, rhythm, rng, sixteenths=False):
    """Returns notes as (time_s, length_s, midi)."""
    notes = []
    idx = SCALE.index(64)
    for slot, length in rhythm:
        bar = start_bar + slot // 8
        tones = CHORD_TONES[bar_root(bar)]
        # random walk that leans toward chord tones on strong beats
        if slot % 2 == 0 and rng.random() < 0.6:
            target = rng.choice([t + 12 for t in tones if t + 12 in SCALE] + [t for t in tones if t in SCALE])
            idx = SCALE.index(target)
        else:
            idx = max(0, min(len(SCALE) - 1, idx + rng.choice([-2, -1, 1, 2])))
        t = (start_bar * 8 + slot) * EIGHTH
        if sixteenths and length == 1 and rng.random() < 0.5:
            # split into two 16ths
            n2 = max(0, min(len(SCALE) - 1, idx + rng.choice([-1, 1])))
            notes.append((t, EIGHTH / 2, SCALE[idx]))
            notes.append((t + EIGHTH / 2, EIGHTH / 2, SCALE[n2]))
            idx = n2
        else:
            notes.append((t, length * EIGHTH, SCALE[idx]))
    return notes


def answer_phrase(call, shift_bars, rng):
    """Player answers the opponent: same rhythm, melody nudged."""
    out = []
    for t, length, m in call:
        i = SCALE.index(m)
        if rng.random() < 0.35:
            i = max(0, min(len(SCALE) - 1, i + rng.choice([-1, 1, 2])))
        out.append((t + shift_bars * 4 * SPB, length, SCALE[i]))
    return out


rng = random.Random(7)
opp_notes, bf_notes, sections = [], [], []
bar = INTRO_BARS
for r in range(ROUNDS):
    rhythm = RHYTHMS[r % len(RHYTHMS)]
    hard_part = r >= ROUNDS // 2
    call = make_phrase(bar, rhythm, rng, sixteenths=hard_part)
    opp_notes += call
    sections.append((bar, 0))
    bf_notes += answer_phrase(call, 2, rng)
    sections.append((bar + 2, 1))
    bar += 4
FINALE_START = bar
for half in range(2):
    duet = make_phrase(bar, RHYTHMS[half], rng, sixteenths=True)
    opp_notes += [(t, l, m - 12 if m >= 69 else m) for t, l, m in duet]   # opponent a bit lower
    bf_notes += duet
    bar += 2
sections.append((FINALE_START, 1))
SONG_LEN = TOTAL_BARS * 4 * SPB


# --------------------------------------------------------------------------
# Audio
# --------------------------------------------------------------------------
def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def pulse(freq, dur, duty=0.5, vib=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (1 + vib * np.sin(2 * np.pi * 5.5 * t) * np.clip(t / 0.15 - 0.5, 0, 1))
    phase = np.cumsum(f) / SR
    return np.where((phase % 1.0) < duty, 1.0, -1.0)


def tri(freq, dur):
    n = int(dur * SR)
    phase = np.arange(n) * freq / SR
    return 2 * np.abs(2 * (phase % 1.0) - 1) - 1


def env(n, a=0.005, r=0.04, sustain=1.0):
    e = np.full(n, sustain)
    ai, ri = int(a * SR), int(r * SR)
    if ai:
        e[:ai] = np.linspace(0, sustain, ai)
    if ri and ri < n:
        e[-ri:] *= np.linspace(1, 0, ri)
    return e


def add(buf, t, sig):
    i = int(t * SR)
    j = min(len(buf), i + len(sig))
    if i < len(buf):
        buf[i:j] += sig[: j - i]


def kick():
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    f = 50 + 120 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14)


def snare():
    n = int(0.18 * SR)
    t = np.arange(n) / SR
    noise = np.random.uniform(-1, 1, n)
    return (noise * 0.7 + 0.3 * np.sin(2 * np.pi * 190 * t)) * np.exp(-t * 22)


def hat(open_=False):
    n = int((0.12 if open_ else 0.04) * SR)
    t = np.arange(n) / SR
    noise = np.random.uniform(-1, 1, n)
    noise = np.diff(noise, prepend=0)  # brighter
    return noise * np.exp(-t * (25 if open_ else 90))


def build_inst():
    buf = np.zeros(int((SONG_LEN + 1) * SR))
    K, S, H, HO = kick(), snare(), hat(), hat(True)
    for b in range(TOTAL_BARS):
        t0 = b * 4 * SPB
        root = bar_root(b)
        drums = b >= 2 and b < TOTAL_BARS - 1
        finale = FINALE_START <= b < FINALE_START + FINALE_BARS
        for beat in range(4):
            tb = t0 + beat * SPB
            if drums:
                add(buf, tb, K * 0.9)
                if beat % 2 == 1:
                    add(buf, tb, S * 0.55)
                if finale:
                    add(buf, tb + EIGHTH, K * 0.6)
            for e in range(2):
                te = tb + e * EIGHTH
                if drums:
                    add(buf, te, (HO if e == 1 and finale else H) * 0.22)
                # bass: root eighths, octave jump on off-beats
                bm = root - 24 + (12 if e == 1 else 0)
                sig = tri(midi_hz(bm), EIGHTH * 0.9)
                add(buf, te, sig * env(len(sig), r=0.02) * 0.35)
        # arpeggio of chord tones in 16ths, quiet
        tones = CHORD_TONES[root]
        for s in range(16):
            m = tones[s % 3] + (12 if (s // 3) % 2 else 0)
            sig = pulse(midi_hz(m), SPB / 4 * 0.8, duty=0.125)
            add(buf, t0 + s * SPB / 4, sig * env(len(sig), r=0.03) * (0.06 if b >= INTRO_BARS else 0.09))
    # crash at finale start
    crash = np.random.uniform(-1, 1, int(1.2 * SR)) * np.exp(-np.arange(int(1.2 * SR)) / SR * 3)
    add(buf, FINALE_START * 4 * SPB, np.diff(crash, prepend=0) * 0.25)
    return buf


def sing(notes, duty, octave, gain):
    buf = np.zeros(int((SONG_LEN + 1) * SR))
    for t, length, m in notes:
        dur = max(length * 0.92, 0.06)
        f = midi_hz(m + 12 * octave)
        sig = pulse(f, dur, duty=duty, vib=0.012) * 0.7 + pulse(f * 1.003, dur, duty=duty) * 0.3
        add(buf, t, sig * env(len(sig), a=0.01, r=0.05, sustain=1.0) * gain)
    return buf


def save_ogg(buf, path):
    buf = buf / max(1e-9, np.max(np.abs(buf))) * 0.89
    data = (np.repeat(buf[:, None], 2, axis=1) * 32767).astype("<i2")
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "a.wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(data.tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "5", path], check=True)


# --------------------------------------------------------------------------
# Charts
# --------------------------------------------------------------------------
def to_dir(m):
    """Lower notes go left/down, higher go up/right."""
    i = SCALE.index(m) if m in SCALE else SCALE.index(m + 12)
    return [0, 1, 2, 3, 1, 2, 0, 3, 2, 3, 1, 3][i]


def chart_notes(notes, diff):
    out, last = [], {}
    for t, length, m in notes:
        ms = round(t * 1000)
        slot = round(t / (EIGHTH / 2))  # 16th-note grid
        if diff == "easy" and slot % 4 != 0:
            continue
        if diff == "normal" and slot % 2 != 0:
            continue
        d = to_dir(m)
        # never stack two notes in one lane closer than a 16th apart
        if d in last and ms - last[d] < EIGHTH * 500:
            d = (d + 1) % 4
        last[d] = ms
        hold = round((length - EIGHTH) * 1000) if length >= 2 * EIGHTH else 0
        out.append({"time": ms, "id": d, "sLen": max(0, hold), "type": 0})
    return out


def build_chart(diff, speed):
    events = [{"time": round(b * 4 * SPB * 1000), "name": "Camera Movement", "params": [who]} for b, who in sections]
    events.insert(0, {"time": 0, "name": "Camera Movement", "params": [0]})
    return {
        "strumLines": [
            {"characters": [CHAR], "type": 0, "position": "dad", "visible": True, "keyCount": 4,
             "notes": chart_notes(opp_notes, diff)},
            {"characters": ["bf"], "type": 1, "position": "boyfriend", "visible": True, "keyCount": 4,
             "notes": chart_notes(bf_notes, diff)},
            {"characters": ["gf"], "type": 2, "position": "girlfriend", "visible": False, "keyCount": 4,
             "notes": []},
        ],
        "events": events,
        "codenameChart": True,
        "chartVersion": "1.6.0",
        "scrollSpeed": speed,
        "stage": STAGE,
        "noteTypes": [],
    }


# --------------------------------------------------------------------------
# Pixel art
# --------------------------------------------------------------------------
PAL = {
    "o": (20, 16, 36), "k": (40, 34, 68), "c": (51, 214, 255), "C": (150, 240, 255),
    "m": (255, 64, 170), "M": (255, 150, 210), "s": (255, 205, 170), "w": (255, 255, 255),
    "g": (60, 255, 140), "y": (255, 230, 80), "d": (30, 110, 160),
}
FW, FH = 40, 48  # frame size in art pixels (drawn at 6x in game)


def rect(d, x, y, w, h, col):
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=PAL[col])


def draw_face(d, x, y, mood, look=(0, 0)):
    """Screen-face on the cube head. mood: idle/sing/sad"""
    lx, ly = look
    rect(d, x, y, 14, 9, "o")
    col = "g" if mood != "sad" else "m"
    # eyes
    rect(d, x + 3 + lx, y + 2 + ly, 2, 2 if mood != "sad" else 1, col)
    rect(d, x + 9 + lx, y + 2 + ly, 2, 2 if mood != "sad" else 1, col)
    if mood == "sing":
        rect(d, x + 5 + lx, y + 5 + ly, 4, 3, col)
    elif mood == "sad":
        rect(d, x + 5, y + 6, 4, 1, col)
        rect(d, x + 4, y + 7, 1, 1, col)
        rect(d, x + 9, y + 7, 1, 1, col)
    else:
        rect(d, x + 5 + lx, y + 6 + ly, 4, 1, col)
        rect(d, x + 4 + lx, y + 5 + ly, 1, 1, col)
        rect(d, x + 9 + lx, y + 5 + ly, 1, 1, col)


def draw_head(d, x, y, mood, look=(0, 0)):
    rect(d, x - 1, y - 1, 20, 17, "o")           # outline
    rect(d, x, y, 18, 15, "c")                   # cube head
    rect(d, x, y, 18, 2, "C")                    # highlight
    rect(d, x + 16, y + 2, 2, 13, "d")           # shade
    draw_face(d, x + 2, y + 3, mood, look)
    # headphones
    rect(d, x - 3, y + 4, 3, 7, "m")
    rect(d, x + 18, y + 4, 3, 7, "m")
    rect(d, x - 1, y - 3, 20, 2, "m")
    # antenna
    rect(d, x + 8, y - 6, 2, 3, "o")
    rect(d, x + 7, y - 8, 4, 2, "y")


def draw_pix(pose, frame):
    img = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    bob = 1 if frame == 1 else 0
    hx, hy, look, mood = 11, 6 + bob, (0, 0), "sing"
    lean = 0
    if pose == "idle":
        mood = "idle"
    elif pose == "left":
        lean, look = -2, (-1, 0)
    elif pose == "right":
        lean, look = 2, (1, 0)
    elif pose == "up":
        hy -= 2
        look = (0, -1)
    elif pose == "down":
        hy += 3
        look = (0, 1)
    hx += lean
    by = 23 + (3 if pose == "down" else 0) + bob
    # legs
    rect(d, 14, 38, 4, 9, "o")
    rect(d, 22, 38, 4, 9, "o")
    rect(d, 15, 38, 2, 8, "k")
    rect(d, 23, 38, 2, 8, "k")
    rect(d, 13, 45, 6, 3, "w")
    rect(d, 21, 45, 6, 3, "w")
    # hoodie body
    bx = 12 + lean // 2
    rect(d, bx - 1, by - 1, 18, 17 - (3 if pose == "down" else 0) - bob + 1, "o")
    rect(d, bx, by, 16, 15 - (3 if pose == "down" else 0) - bob, "m")
    rect(d, bx + 6, by + 3, 4, 4, "M")          # pixel logo
    rect(d, bx + 7, by + 4, 2, 2, "w")
    # arms
    if pose == "left":
        rect(d, bx - 9, by + 2, 9, 4, "o"); rect(d, bx - 8, by + 3, 8, 2, "m"); rect(d, bx - 11, by + 2, 3, 4, "s")
        rect(d, bx + 16, by + 2, 3, 9, "o"); rect(d, bx + 16, by + 3, 2, 7, "m")
    elif pose == "right":
        rect(d, bx + 16, by + 2, 9, 4, "o"); rect(d, bx + 16, by + 3, 8, 2, "m"); rect(d, bx + 24, by + 2, 3, 4, "s")
        rect(d, bx - 3, by + 2, 3, 9, "o"); rect(d, bx - 2, by + 3, 2, 7, "m")
    elif pose == "up":
        rect(d, bx - 3, by - 9, 4, 11, "o"); rect(d, bx - 2, by - 8, 2, 10, "m"); rect(d, bx - 3, by - 12, 4, 3, "s")
        rect(d, bx + 15, by - 9, 4, 11, "o"); rect(d, bx + 16, by - 8, 2, 10, "m"); rect(d, bx + 15, by - 12, 4, 3, "s")
    elif pose == "down":
        rect(d, bx - 4, by + 4, 4, 10, "o"); rect(d, bx - 3, by + 5, 2, 8, "m"); rect(d, bx - 4, by + 13, 4, 3, "s")
        rect(d, bx + 16, by + 4, 4, 10, "o"); rect(d, bx + 17, by + 5, 2, 8, "m"); rect(d, bx + 16, by + 13, 4, 3, "s")
    else:
        rect(d, bx - 3, by + 2, 3, 10, "o"); rect(d, bx - 2, by + 3, 2, 8, "m"); rect(d, bx - 3, by + 11, 3, 3, "s")
        rect(d, bx + 16, by + 2, 3, 10, "o"); rect(d, bx + 16, by + 3, 2, 8, "m"); rect(d, bx + 16, by + 11, 3, 3, "s")
    draw_head(d, hx, hy, mood, look)
    return img


def build_character():
    poses = [("idle", "idle", 4), ("left", "left", 2), ("down", "down", 2), ("up", "up", 2), ("right", "right", 2)]
    frames = []
    for name, pose, count in poses:
        for f in range(count):
            # idle: 0,0,1,1 so the bob reads at 24fps; sing: hit frame then settle
            src = (f // 2) if name == "idle" else (0 if f == 0 else 1)
            frames.append((name, f, draw_pix(pose, src)))
    pad = 2
    sheet = Image.new("RGBA", ((FW + pad) * len(frames), FH), (0, 0, 0, 0))
    xml = ['<?xml version="1.0" encoding="utf-8"?>', f'<TextureAtlas imagePath="{CHAR}.png">']
    for i, (name, f, img) in enumerate(frames):
        x = i * (FW + pad)
        sheet.paste(img, (x, 0))
        xml.append(f'\t<SubTexture name="{name}{f:04d}" x="{x}" y="0" width="{FW}" height="{FH}"/>')
    xml.append("</TextureAtlas>")
    sheet.save(p("images", "characters", f"{CHAR}.png"))
    write(p("images", "characters", f"{CHAR}.xml"), "\n".join(xml) + "\n")

    write(p("data", "characters", f"{CHAR}.xml"), f"""<!DOCTYPE codename-engine-character>
<character x="60" y="380" sprite="{CHAR}" icon="{CHAR}" color="#33D6FF" scale="6" antialiasing="false" holdTime="4" camx="120" camy="-40">
	<anim name="idle" anim="idle" x="0" y="0" fps="12" loop="false"/>
	<anim name="singLEFT" anim="left" x="0" y="0" fps="12" loop="false"/>
	<anim name="singDOWN" anim="down" x="0" y="0" fps="12" loop="false"/>
	<anim name="singUP" anim="up" x="0" y="0" fps="12" loop="false"/>
	<anim name="singRIGHT" anim="right" x="0" y="0" fps="12" loop="false"/>
</character>
""")

    # Health icon: 2 frames of 150x150 (normal, losing)
    icon = Image.new("RGBA", (50, 25), (0, 0, 0, 0))
    for i, mood in enumerate(["idle", "sad"]):
        tile = Image.new("RGBA", (25, 25), (0, 0, 0, 0))
        draw_head(ImageDraw.Draw(tile), 3, 8, mood)
        icon.paste(tile, (i * 25, 0))
    icon.resize((300, 150), Image.NEAREST).save(p("images", "icons", f"{CHAR}.png"))

    # Story menu character
    write(p("data", "weeks", "characters", f"{CHAR}.xml"),
          f'<!DOCTYPE codename-engine-week-character>\n<char scale="1" x="40" y="60"/>\n')
    week_img = draw_pix("idle", 0).resize((FW * 5, FH * 5), Image.NEAREST)
    week_img.save(p("images", "menus", "storymenu", "characters", f"{CHAR}.png"))


def build_stage():
    W, H = 420, 190
    rnd = random.Random(3)
    sky = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(sky)
    for y in range(H):  # banded pixel gradient
        band = y // 12
        c = (18 + band * 3, 12 + band * 2, 44 + band * 6)
        d.line([(0, y), (W, y)], fill=c)
    for _ in range(120):
        x, y = rnd.randrange(W), rnd.randrange(H - 60)
        d.point((x, y), fill=rnd.choice([(255, 255, 255), (150, 240, 255), (255, 150, 210)]))
    # city of pixel blocks
    x = 0
    while x < W:
        w, h = rnd.randint(14, 30), rnd.randint(30, 90)
        d.rectangle([x, H - h, x + w, H], fill=(30, 26, 60))
        for wy in range(H - h + 4, H - 4, 6):
            for wx in range(x + 3, x + w - 3, 5):
                if rnd.random() < 0.4:
                    d.rectangle([wx, wy, wx + 1, wy + 2], fill=rnd.choice([(51, 214, 255), (255, 64, 170), (255, 230, 80)]))
        x += w + rnd.randint(1, 4)
    sky.save(p("images", "stages", STAGE, "sky.png"))

    floor = Image.new("RGBA", (W, 50))
    d = ImageDraw.Draw(floor)
    d.rectangle([0, 0, W, 50], fill=(22, 18, 40))
    for gx in range(0, W, 10):
        d.line([(gx, 0), (gx, 50)], fill=(255, 64, 170))
    for gy in range(0, 50, 7):
        d.line([(0, gy), (W, gy)], fill=(51, 214, 255))
    d.rectangle([0, 0, W, 1], fill=(150, 240, 255))
    floor.save(p("images", "stages", STAGE, "floor.png"))

    # glowing sign, pulsed on beat by the stage script
    sign = Image.new("RGBA", (70, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(sign)
    d.rectangle([0, 0, 69, 15], outline=(255, 64, 170))
    d.text((6, 2), "PIXEL LAB", fill=(150, 240, 255), font=ImageFont.load_default())
    sign.save(p("images", "stages", STAGE, "sign.png"))

    write(p("data", "stages", f"{STAGE}.xml"), f"""<!DOCTYPE codename-engine-stage>
<stage zoom="0.85" name="Pixel Lab" folder="stages/{STAGE}/" startCamPosX="900" startCamPosY="500">
	<sprite name="sky" x="-700" y="-450" sprite="sky" scale="6" antialiasing="false" scroll="0.3" updateHitbox="true"/>
	<sprite name="sign" x="460" y="-120" sprite="sign" scale="6" antialiasing="false" scroll="0.5" updateHitbox="true"/>
	<sprite name="floor" x="-900" y="760" sprite="floor" scale="6" antialiasing="false" scroll="1" updateHitbox="true"/>
	<girlfriend/>
	<dad/>
	<boyfriend/>
</stage>
""")
    write(p("data", "stages", f"{STAGE}.hx"), """// Pixel Lab stage: the sign blinks with the beat and the sky drifts.
var skyStartX:Float = 0;

function postCreate() {
	skyStartX = sky.x;
}

function beatHit(curBeat:Int) {
	sign.alpha = 1;
	sign.color = (curBeat % 2 == 0) ? 0xFFFFFFFF : 0xFFFF9AD5;
}

function update(elapsed:Float) {
	if (sign.alpha > 0.55) sign.alpha -= elapsed * 1.5;
	sky.x = skyStartX + Math.sin(Conductor.songPosition / 4000) * 25;
}
""")


def build_week():
    write(p("data", "weeks", "weeks", f"{STAGE}.xml"), f"""<!DOCTYPE codename-engine-week>
<week name="PIXEL LAB" chars="{CHAR},bf,gf" sprite="{STAGE}">
	<song>{SONG}</song>
</week>
""")
    img = Image.new("RGBA", (64, 12), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((1, 0), "PIXEL LAB", fill=(51, 214, 255), font=ImageFont.load_default())
    img.resize((64 * 6, 12 * 6), Image.NEAREST).save(p("images", "menus", "storymenu", "weeks", f"{STAGE}.png"))


def build_song():
    write(p("songs", SONG, "meta.json"), json.dumps({
        "displayName": "Pixel Pulse",
        "bpm": float(BPM),
        "icon": CHAR,
        "color": "#33D6FF",
        "difficulties": ["easy", "normal", "hard"],
        "coopAllowed": True,
        "opponentModeAllowed": True,
        "needsVoices": True,
    }, indent="\t") + "\n")
    for diff, speed in [("easy", 1.6), ("normal", 2.0), ("hard", 2.5)]:
        write(p("songs", SONG, "charts", f"{diff}.json"), json.dumps(build_chart(diff, speed), indent="\t") + "\n")

    finale_beat = FINALE_START * 4
    end_beat = (FINALE_START + FINALE_BARS) * 4
    write(p("songs", SONG, "scripts", "pulse.hx"), f"""// Pixel Pulse: camera bumps and a flash when the duet finale hits.
var finaleBeat:Int = {finale_beat};
var endBeat:Int = {end_beat};

function beatHit(curBeat:Int) {{
	if (curBeat == finaleBeat) {{
		camGame.flash(0xFFFFFFFF, 0.5);
		defaultCamZoom += 0.08;
	}}
	if (curBeat >= finaleBeat && curBeat < endBeat) {{
		camGame.zoom += 0.02;
		camHUD.zoom += 0.03;
	}}
	if (curBeat == endBeat) defaultCamZoom -= 0.08;
}}
""")

    print("rendering audio...")
    save_ogg(build_inst(), p("songs", SONG, "song", "Inst.ogg"))
    voices = sing(opp_notes, 0.5, 0, 0.5) + sing(bf_notes, 0.25, 0, 0.5)
    save_ogg(voices, p("songs", SONG, "song", "Voices.ogg"))


def main():
    if os.path.isdir(MOD):
        shutil.rmtree(MOD)
    build_character()
    build_stage()
    build_week()
    build_song()
    write(p("data", "config", "credits.xml"), """<!DOCTYPE codename-engine-credits>
<credits>
	<credit name="VividP1xels" desc="Pixel Pulse mod" color="#33D6FF"/>
</credits>
""")
    print(f"built {MOD}  ({TOTAL_BARS} bars, {SONG_LEN:.1f}s, "
          f"{len(opp_notes)} opponent notes, {len(bf_notes)} player notes)")


if __name__ == "__main__":
    main()
