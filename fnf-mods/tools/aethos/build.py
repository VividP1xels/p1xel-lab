#!/usr/bin/env python3
"""Codename Engine build of the Aethos horror mod: one test song so far.

Artists' drawings are read from fnf-mods/aethos-private/art (kept out of git) and
everything built goes to fnf-mods/aethos-private/. Stage and music are placeholders.

Run:  python3 fnf-mods/tools/aethos/build.py [--no-audio]
"""
import json
import os
import shutil
import sys
import zipfile

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "voices")]
import jerald  # noqa: E402
import marvin  # noqa: E402
import music   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
PRIV = os.path.join(ROOT, "aethos-private")
MOD = os.path.join(PRIV, "codename")
TITLE = "Test Song"        # the real name goes here
SONG, CHAR, PLAYER, STAGE = "song-one", "wretched-jerald", "marvin", "red-void"
PLAYER_ANIMS = (("idle", "idle"), ("singLEFT", "left"), ("singDOWN", "down"), ("singUP", "up"), ("singRIGHT", "right"),
         ("singLEFTmiss", "miss"), ("singDOWNmiss", "miss"), ("singUPmiss", "miss"), ("singRIGHTmiss", "miss"),
         ("firstDeath", "dead"), ("deathLoop", "dead"), ("deathConfirm", "dead"))

# (16th slot, length, scale degree)
A1 = [(0, 3, 0), (3, 3, 0), (6, 2, 2), (8, 4, 4), (12, 4, 3), (16, 3, 0), (19, 3, 0), (22, 2, -1), (24, 8, -3)]
A2 = [(0, 2, 4), (2, 2, 4), (4, 2, 5), (6, 2, 4), (8, 4, 2), (12, 4, 0), (16, 3, 4), (19, 3, 3), (22, 2, 2), (24, 8, 0)]
A3 = [(0, 3, 7), (3, 3, 5), (6, 2, 4), (8, 2, 5), (10, 2, 4), (12, 4, 2), (16, 2, 3), (18, 2, 2), (20, 4, -1), (24, 8, 0)]
A4 = [(0, 6, 4), (6, 2, 5), (8, 6, 7), (14, 2, 5), (16, 4, 4), (20, 4, 2), (24, 4, 3), (28, 4, -1)]
G1 = [(0, 2, 7), (2, 1, 7), (3, 1, 5), (4, 2, 4), (6, 2, 5), (8, 3, 7), (11, 3, 8), (14, 2, 7)]
G2 = [(0, 2, 4), (2, 2, 5), (4, 3, 7), (7, 1, 5), (8, 2, 4), (10, 2, 2), (12, 4, 0)]
G3 = [(0, 1, 0), (1, 1, 2), (2, 2, 4), (4, 1, 5), (5, 1, 4), (6, 2, 2), (8, 4, 7), (12, 4, 4)]
G4 = [(0, 3, 8), (3, 3, 7), (6, 2, 5), (8, 2, 4), (10, 2, 5), (12, 4, 7)]
S1 = [(0, 8, 0), (8, 8, -1), (16, 16, -3)]
S2 = [(0, 8, 4), (8, 8, 5), (16, 12, 4), (28, 4, 2)]
F1 = [(0, 1, 7), (1, 1, 5), (2, 2, 4), (4, 1, 7), (5, 1, 5), (6, 2, 4), (8, 2, 5), (10, 1, 4), (11, 1, 2), (12, 4, 0),
      (16, 2, 4), (18, 1, 5), (19, 1, 7), (20, 2, 8), (22, 2, 7), (24, 3, 5), (27, 3, 4), (30, 2, 2)]
F2 = [(0, 2, 0), (2, 2, 0), (4, 1, 2), (5, 1, 4), (6, 2, 5), (8, 2, 7), (10, 2, 5), (12, 1, 4), (13, 1, 5), (14, 2, 4),
      (16, 2, 9), (18, 2, 7), (20, 1, 5), (21, 1, 4), (22, 2, 2), (24, 8, 0)]


def song():
    s = music.Song(TITLE, SONG, 144, 5, 65, seed=9, opp_voice="shadow", dist=True)
    s.voices["bf"] = "marvin"
    s.section("intro", 4, ["i", "II"], 0, drums="heart", drone=True, tick=True, pad=False, sfx=[(2, 0, "creak", -.7)])
    v = s.section("verse", 16, ["i", "i", "VI", "V"], 1, drums="groove", bass="pluck", drone=True)
    s.trade(v["start"], [A1, A2, A3, A4])
    c = s.section("grin", 16, ["i", "VI", "iv", "V"], 2, drums="groove", bass="drive", arp=True, riser=1, roll=True)
    s.trade(c["start"], [G1, G2, G3, G4, G2, G1, G4, G3], each_bars=1)
    b = s.section("quiet", 9, ["i", "II"], 0, drums="none", drone=True, tick=True, pad=False, sfx=[(1, 0, "whisper", .5), (5, 0, "knock", -.7)])
    s.trade(b["start"], [S1, S2])                       # its last bar is the scare
    d = s.section("drop", 24, ["i", "VI", "iv", "V"], 3, drums="drop", bass="drive", arp=True, stabs=True, impact=True)
    s.trade(d["start"], [F1, F2, F1, A3])
    s.duet(d["start"] + 16, [F2, F1, A4, F2])
    s.section("outro", 3, ["i"], 0, drums="none", drone=True, tapestop=1.4)
    return s


def p(*a):
    f = os.path.join(MOD, *a)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    return f


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def character():
    jerald.build(p("images", "characters", CHAR + ".png"), p("images", "characters", CHAR + ".xml"), p("images", "icons", CHAR + ".png"))
    x, y = 205 - jerald.FX, 762 - jerald.FY
    an = "\n".join(f'\t<anim name="{n}" anim="{q}" x="0" y="0" fps="24" loop="false"/>' for n, q in (
        ("idle", "idle"), ("idle-grin", "grin"), ("idle-bruised", "bruised"), ("singLEFT", "left"), ("singDOWN", "down"), ("singUP", "up"), ("singRIGHT", "right")))
    write(p("data", "characters", CHAR + ".xml"), f"""<!DOCTYPE codename-engine-character>
<character x="{x}" y="{y}" sprite="{CHAR}" icon="{CHAR}" color="#B0202C" holdTime="5" camx="{470 - (100 + jerald.W // 2 + 150 + x)}" camy="{480 - (jerald.H // 2 + y)}">
{an}
</character>
""")


def player():
    marvin.build(p("images", "characters", PLAYER + ".png"), p("images", "characters", PLAYER + ".xml"), p("images", "icons", PLAYER + ".png"))
    x, y = 975 - 770 - marvin.W // 2, 862 - 100 - marvin.H
    an = "\n".join(f'\t<anim name="{n}" anim="{q}" x="0" y="0" fps="24" loop="false"/>' for n, q in PLAYER_ANIMS)
    write(p("data", "characters", PLAYER + ".xml"), f"""<!DOCTYPE codename-engine-character>
<character x="{x}" y="{y}" sprite="{PLAYER}" flipX="true" isPlayer="true" icon="{PLAYER}" color="#8C8C8C" gameOverChar="{PLAYER}" camx="{860 - (770 + marvin.W // 2 - 100 + x)}" camy="{500 - (marvin.H // 2 + y)}">
{an}
</character>
""")


def stage():
    """Placeholder: red storm and a bare floor. Swap in the artist's background."""
    rng = np.random.default_rng(3)
    w, h = 2600, 1500
    n = np.zeros((h, w))
    for k, amp in ((9, 1), (18, .55), (40, .3), (90, .16)):
        n += amp * np.asarray(Image.fromarray(rng.random((k, k * 2)).astype(np.float32)).resize((w, h), Image.BICUBIC))
    n = (n - n.min()) / np.ptp(n)
    r = np.clip(1 - np.abs(n - .5) * 5.2, 0, 1) ** 1.7 * .8 + n * .22
    yy = np.linspace(0, 1, h)[:, None]
    sky = np.dstack([18 + 190 * r * (1.05 - yy * .75), 4 + 30 * r ** 2, 8 + 34 * r ** 2])
    Image.fromarray(sky.clip(0, 255).astype(np.uint8)).save(p("images", "stages", STAGE, "sky.png"), optimize=True)
    g = np.zeros((520, w, 4))
    y = np.linspace(0, 1, 520)[:, None]
    crack = gaussian_filter(rng.random((520, w)), (1, 14))
    crack = (crack - crack.min()) / np.ptp(crack)
    lit = np.exp(-((np.arange(w) - w / 2) / 760.) ** 2)[None] * (1 - y * .7)
    g[..., 0], g[..., 1], g[..., 2] = 16 + 84 * lit * (.6 + .7 * crack), 6 + 16 * lit * crack, 10 + 20 * lit * crack
    g[..., 3] = 255 * np.clip(y * 9, 0, 1)
    Image.fromarray(g.clip(0, 255).astype(np.uint8), "RGBA").save(p("images", "stages", STAGE, "floor.png"), optimize=True)
    write(p("data", "stages", STAGE + ".xml"), f"""<!DOCTYPE codename-engine-stage>
<stage zoom="0.85" name="{STAGE}" folder="stages/{STAGE}/" startCamPosX="640" startCamPosY="450">
	<sprite name="sky" x="-660" y="-420" sprite="sky" scroll="0.4"/>
	<sprite name="floor" x="-660" y="740" sprite="floor" scroll="1"/>
	<dad/>
	<boyfriend/>
</stage>
""")


SCRIPT = open(os.path.join(HERE, "song.hx"), encoding="utf-8").read()


def main():
    audio = "--no-audio" not in sys.argv
    keep = os.path.join(MOD, "songs", SONG, "song")
    if audio and os.path.isdir(MOD):
        shutil.rmtree(MOD)
    character()
    player()
    stage()
    s = song()
    b = {x["kind"]: x["start"] * 4 for x in s.sections}
    write(p("songs", SONG, "meta.json"), json.dumps({"displayName": s.title, "bpm": float(s.bpm), "icon": CHAR, "color": "#B0202C",
          "difficulties": ["easy", "normal", "hard"], "coopAllowed": True, "opponentModeAllowed": True, "needsVoices": True}, indent="\t"))
    for d, v in (("easy", 1.8), ("normal", 2.3), ("hard", 2.8)):
        c = music.build_chart(s, d, v, CHAR, STAGE)
        c["strumLines"] = c["strumLines"][:2]
        c["strumLines"][1]["characters"] = [PLAYER]
        write(p("songs", SONG, "charts", d + ".json"), json.dumps(c, indent="\t"))
        print(d, "player notes", len(c["strumLines"][1]["notes"]))
    write(p("songs", SONG, "scripts", "song.hx"), SCRIPT.replace("__GRIN__", str(b["grin"])).replace("__QUIET__", str(b["quiet"]))
          .replace("__SCARE__", str(b["drop"] - 4)).replace("__DROP__", str(b["drop"])).replace("__OUTRO__", str(b["outro"])))
    if audio or not os.path.isdir(keep):
        inst = s.render_inst()
        i = int(s.tbar(b["drop"] // 4 - 1) * music.SR)
        inst[i:int(s.tbar(b["drop"] // 4) * music.SR)] *= .15       # silence, then the scare
        hit = music.thunk()
        inst[i:i + len(hit)] += hit[: len(inst) - i] * .9
        music.save_ogg(inst, p("songs", SONG, "song", "Inst.ogg"))
        music.save_ogg(s.render_voices(), p("songs", SONG, "song", "Voices.ogg"), .85)
    im = Image.open(os.path.join(PRIV, "art", "4.webp")).convert("RGB")
    im.crop((0, 240, 1200, 915)).resize((1280, 720), Image.LANCZOS).save(p("images", "scare.png"), optimize=True)
    write(p("shaders", "aethos-glitch.frag"), open(os.path.join(HERE, "aethos-glitch.frag")).read())
    write(p("data", "weeks", "weeks", "aethos.xml"), '<!DOCTYPE codename-engine-week>\n<week name="WRETCHED JERALD" chars=",," sprite="week1" bgColor="#3A0A12">\n\t<song>' + SONG + '</song>\n</week>\n')
    write(p("data", "config", "modpack.ini"), '[Common]\nNAME="Aethos (working title)"\nDESCRIPTION="Test build: one song, placeholder music and stage."\nAUTHOR=""\nVERSION="0.1.0"\nAPI_VERSION=3\n\n[Flags]\nDISABLE_WARNING_SCREEN=true\nDISABLE_LANGUAGES=true\n')
    out = os.path.join(PRIV, "Aethos-Test-Codename.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _, fs in os.walk(MOD):
            for f in sorted(fs):
                z.write(os.path.join(base, f), os.path.relpath(os.path.join(base, f), MOD))
    print(out, os.path.getsize(out) // 1024, "KB", f"{s.length():.0f}s", b)


if __name__ == "__main__":
    main()
