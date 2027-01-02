#!/usr/bin/env python3
"""Codename Engine build of the Aethos horror mod: one test song so far.

Artists' drawings are read from fnf-mods/aethos-private/art (kept out of git) and
everything built goes to fnf-mods/aethos-private/.

Run:  python3 fnf-mods/tools/aethos/build.py [--no-audio]
"""
import json
import os
import shutil
import sys
import zipfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "voices")]
import music   # noqa: E402
import track   # noqa: E402
import puppets  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
PRIV = os.path.join(ROOT, "aethos-private")
MOD = os.path.join(PRIV, "codename")
CREDIT = "Puppet sprites: credits to whoever made this"        # swap in the artist's name once known
CREDITS = CREDIT + """
Jeffy voice chromatic: Carrmay
Marvin voice chromatics: the SML Movie Resurgence DWP pack (no FX) and the Endless Aethos V2 DWP pack (ending)
Inspired by Endless Aethos and Infinite Irida
Background: two artists' backgrounds mixed together, credits to whoever made them
Instruments: MuseScore General and FluidR3 soundfonts (MIT licence)
Drums: Forzee Stereo Drumkit, from Hydrogen (GPL)
Word shaping: espeak-ng and mbrola
"""
TITLE = "Voiles"
SHADERS = ("aethos-post", "aethos-room", "aethos-puppet")
# file names, never shown in the game. Mods share one big folder, so a plain "marvin" gets swapped for another mod's.
SONG, CHAR, PLAYER, STAGE = "aethos-voiles", "aethos-wretched-jerald", "marvy-boi", "aethos-piano"
SING = (("idle", "idle"), ("singLEFT", "left"), ("singDOWN", "down"), ("singUP", "up"), ("singRIGHT", "right"))
MISS = tuple((f"sing{d}miss", "miss" + d.lower()) for d in ("LEFT", "DOWN", "UP", "RIGHT")) + tuple((d, "missdown") for d in ("firstDeath", "deathLoop", "deathConfirm"))
# id: (puppet, animations, where the feet go, what the camera looks at, where the engine puts that side, bar colour)
SHADOWS = (("shadow-dad", 18, 831), ("shadow-bf", 790, 828))      # 480 x 160 each, drawn around the feet at (240, 100)
# the background, back to front: (name, scroll speed). It was drawn 2360 wide with its top left corner at STAGE_AT, seen from VIEW.
LAYERS, STAGE_AT, VIEW, ZOOM = (("sky", .80), ("land", .90), ("front", 1)), (-535, 18), (645, 742), .64
CAST = {CHAR: (puppets.JERALD, SING, (258, 931), (560, 735), (100, 100), "B0202C"),
        PLAYER: (puppets.MARVIN, SING + MISS, (1030, 928), (730, 745), (770, 100), "C8553A")}


def p(*a):
    f = os.path.join(MOD, *a)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    return f


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def layer_scale(name):
    """The pictures have more pixels than the 2360 they cover, so they stay sharp on big screens."""
    return round(2360 / Image.open(os.path.join(PRIV, "stage", name + ".png")).width, 6)


def layer_at(scroll):
    """Where a slower layer goes so that everything lines up when the camera looks at VIEW."""
    return [round(a - (v - h) * (1 - scroll)) for a, v, h in zip(STAGE_AT, VIEW, (640, 360))]


def character(cid):
    who, anims, (fx, fy), (cx, cy), (bx, by), col = CAST[cid]
    w, h, ax, ay = puppets.build(who, p("images", "characters", cid + ".png"), p("images", "characters", cid + ".xml"), p("images", "icons", cid + ".png"))
    x, y = fx - bx - ax, fy - by - ay
    me = cid == PLAYER
    extra = f' flipX="true" isPlayer="true" gameOverChar="{cid}"' if me else ""
    an = "\n".join(f'\t<anim name="{n}" anim="{q}0" x="0" y="0" fps="12" loop="false"/>' for n, q in anims)
    write(p("data", "characters", cid + ".xml"), f"""<!DOCTYPE codename-engine-character>
<character x="{x}" y="{y}" sprite="{cid}" icon="{cid}" color="#{col}" holdTime="5"{extra} camx="{cx - (bx + w // 2 + (-100 if me else 150) + x)}" camy="{cy - (by + h // 2 - 100 + y)}">
{an}
</character>
""")
    write(os.path.join(PRIV, cid + ".json"), json.dumps([w, h, ax, ay]))        # for vslice.py


def stage():
    """The piano in front of the two houses: layers made by mix_backgrounds.py into aethos-private/stage."""
    for n, _ in LAYERS:
        im = Image.open(os.path.join(PRIV, "stage", n + ".png"))
        im.save(p("images", "stages", STAGE, n + ".png"))
    y, x = np.mgrid[0:160, 0:480].astype(float)                   # a dark spot under each foot, and a soft one around both
    for (name, _, _), feet in zip(SHADOWS, (((72, -46, 66, 15), (-78, -6, 72, 17), (-120, -34, 95, 18)), ((-48, -40, 58, 14), (62, 0, 62, 16), (95, -14, 50, 15)))):
        light = 1 - .62 * np.clip(1.15 - np.hypot((x - 240) / 215, (y - 84) / 62), 0, 1)
        for i, (fx, fy, rx, ry) in enumerate(feet):
            d = np.hypot((x - 240 - fx) / rx, np.where(y > 100 + fy, .62, 1) * (y - 100 - fy) / ry)      # longer towards us: the light is behind them
            light *= 1 - (.88 if i < 2 else .45) * np.clip(1.35 - d, 0, 1) ** 1.1
        rim = np.clip(np.minimum(np.minimum(x, 479 - x) / 40, np.minimum(y, 159 - y) / 14), 0, 1)
        Image.fromarray(np.dstack([np.zeros((160, 480, 3)), (1 - light).clip(0, 1) * rim * 245]).astype(np.uint8), "RGBA").save(p("images", "stages", STAGE, name + ".png"))
    sh = "\n".join(f'\t<sprite name="{n}" x="{x}" y="{y}" sprite="{n}"/>' for n, x, y in SHADOWS)
    back = "\n".join('\t<sprite name="%s" x="%d" y="%d" sprite="%s" scroll="%s" scale="%s" updateHitbox="true"/>' % (n, *layer_at(k), n, k, layer_scale(n)) for n, k in LAYERS)
    write(p("data", "stages", STAGE + ".xml"), f"""<!DOCTYPE codename-engine-stage>
<stage zoom="{ZOOM}" name="{STAGE}" folder="stages/{STAGE}/" startCamPosX="{VIEW[0]}" startCamPosY="{VIEW[1]}">
{back}
{sh}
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
    for c in CAST:
        character(c)
    stage()
    s = track.make(TITLE, SONG)
    b = {x["kind"]: x["start"] * 4 for x in s.sections}
    write(p("songs", SONG, "meta.json"), json.dumps({"displayName": s.title, "bpm": float(s.bpm), "icon": CHAR, "color": "#B0202C",
          "difficulties": ["easy", "normal", "hard"], "coopAllowed": True, "opponentModeAllowed": True, "needsVoices": True}, indent="\t"))
    for d, v in (("easy", 1.8), ("normal", 2.4), ("hard", 3.0)):
        c = music.build_chart(s, d, v, CHAR, STAGE)
        c["strumLines"] = c["strumLines"][:2]
        c["strumLines"][1]["characters"] = [PLAYER]
        write(p("songs", SONG, "charts", d + ".json"), json.dumps(c, indent="\t"))
        print(d, "player notes", len(c["strumLines"][1]["notes"]))
    write(p("songs", SONG, "scripts", "song.hx"), SCRIPT.replace("__DROPONE__", str(b["drop1"])).replace("__GRIN__", str(b["grin"])).replace("__QUIET__", str(b["quiet"]))
          .replace("__SCARE__", str(b["drop"] - 4)).replace("__DROP__", str(b["drop"])).replace("__OUTRO__", str(b["outro"]))
          .replace("__SLAM__", str(b["drop"] + 64)).replace("__LAST__", str(b["drop"] + 96)).replace("__VERSE__", str(b["verse"])).replace("__LINES__", json.dumps(track.subtitles(s))))
    if audio or not os.path.isdir(keep):
        inst, _, vox = track.render(s)
        track.save_ogg(inst, p("songs", SONG, "song", "Inst.ogg"), track.INST)
        track.save_ogg(sum(vox.values()), p("songs", SONG, "song", "Voices.ogg"), track.VOX)
        for who, cid in (("jeffy", CHAR), ("marvin", PLAYER)):    # for vslice.py
            track.save_ogg(vox[who], os.path.join(PRIV, "voices", f"Voices-{cid}.ogg"), track.VOX)
    im = Image.open(os.path.join(PRIV, "art", "4.webp")).convert("RGB")
    im.crop((0, 240, 1200, 915)).resize((1280, 720), Image.LANCZOS).save(p("images", "aethos-scare.png"), optimize=True)
    for f in SHADERS:
        write(p("shaders", f + ".frag"), open(os.path.join(HERE, f + ".frag")).read())
    write(p("data", "weeks", "weeks", "aethos-week-one.xml"), '<!DOCTYPE codename-engine-week>\n<week name="WRETCHED JERALD" chars=",," sprite="week1" bgColor="#3A0A12">\n\t<song>' + SONG + '</song>\n</week>\n')
    write(p("data", "config", "modpack.ini"), '[Common]\nNAME="Aethos (working title)"\nDESCRIPTION="Test build: one song. ' + CREDIT + '"\nAUTHOR=""\nVERSION="0.5.0"\nAPI_VERSION=3\n\n[Flags]\nDISABLE_WARNING_SCREEN=true\nDISABLE_LANGUAGES=true\n')
    write(p("CREDITS.txt"), CREDITS)
    out = os.path.join(PRIV, "Aethos-Test-Codename.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _, fs in os.walk(MOD):
            for f in sorted(fs):
                z.write(os.path.join(base, f), os.path.relpath(os.path.join(base, f), MOD))
    print(out, os.path.getsize(out) // 1024, "KB", f"{s.length():.0f}s", b)


if __name__ == "__main__":
    main()
