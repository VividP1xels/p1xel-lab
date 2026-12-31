#!/usr/bin/env python3
"""Official FNF app (V-Slice, API 0.8.x; Android, iOS, PC) version of the Codename
build made by build.py. Output: fnf-mods/aethos-private/Aethos-Test-App.zip;
unzip and put the folder in the game's mods folder.

Run:  python3 fnf-mods/tools/aethos/vslice.py [--no-audio]
"""
import json
import os
import re
import shutil
import sys
import zipfile
from multiprocessing import Pool

from PIL import Image

import build
import jerald
import music

CNE, MOD = build.MOD, os.path.join(build.PRIV, "mobile")
SONG, CHAR, PLAYER, STAGE = build.SONG, build.CHAR, build.PLAYER, build.STAGE


def p(*a):
    f = os.path.join(MOD, *a)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    return f


def js(path, obj):
    build.write(path, json.dumps(obj, indent=2) + "\n")


def copy(a, b):
    shutil.copy(os.path.join(CNE, a), p(*b.split("/")))


def sing(who):
    music.save_ogg(build.song().render_voices(who), p("songs", SONG, f"Voices-{PLAYER if who == 'bf' else CHAR}.ogg"), .85)


def main():
    if "--no-audio" not in sys.argv or not os.path.isdir(os.path.join(MOD, "songs")):
        shutil.rmtree(MOD, ignore_errors=True)
        with Pool(2) as pool:
            pool.map(sing, ["bf", "opp"])
    s = build.song()
    beats = {x["kind"]: x["start"] * 4 for x in s.sections}
    copy(f"songs/{SONG}/song/Inst.ogg", f"songs/{SONG}/Inst.ogg")
    notes, scroll, events = {}, {}, []
    for d in ("easy", "normal", "hard"):
        c = json.load(open(os.path.join(CNE, "songs", SONG, "charts", d + ".json")))
        scroll[d] = c["scrollSpeed"]
        notes[d] = sorted(({"t": n["time"], "d": n["id"] + (4 if ln["type"] == 0 else 0), **({"l": n["sLen"]} if n["sLen"] else {})}
                           for ln in c["strumLines"] for n in ln["notes"]), key=lambda n: (n["t"], n["d"]))
        events = [{"t": e["time"], "e": "FocusCamera", "v": 1 - e["params"][0]} for e in c["events"]]
    js(p("data", "songs", SONG, f"{SONG}-chart.json"), {"version": "2.0.0", "scrollSpeed": scroll, "events": events, "notes": notes, "generatedBy": "vslice.py"})
    js(p("data", "songs", SONG, f"{SONG}-metadata.json"), {
        "version": "2.2.4", "songName": s.title, "artist": "Placeholder", "charter": "Placeholder", "offsets": {},
        "playData": {"songVariations": [], "difficulties": ["easy", "normal", "hard"],
                     "characters": {"player": PLAYER, "girlfriend": "", "opponent": CHAR, "playerVocals": [PLAYER], "opponentVocals": [CHAR]},
                     "stage": STAGE, "noteStyle": "funkin", "ratings": {"easy": 3, "normal": 5, "hard": 7},
                     "previewStart": int(beats["grin"] * s.spb * 1000), "previewEnd": int(beats["grin"] * s.spb * 1000) + 15000},
        "generatedBy": "vslice.py", "timeChanges": [{"t": 0, "b": 0, "bpm": s.bpm, "bt": [4, 4, 4, 4]}]})
    for e in ("png", "xml"):
        copy(f"images/characters/{CHAR}.{e}", f"images/characters/{CHAR}.{e}")
    copy(f"images/icons/{CHAR}.png", f"images/icons/icon-{CHAR}.png")
    copy("images/scare.png", "images/aethos-scare.png")
    copy("shaders/aethos-glitch.frag", "shaders/aethos-glitch.frag")
    js(p("data", "characters", CHAR + ".json"), {
        "version": "1.0.0", "name": "Wretched Jerald", "renderType": "sparrow", "assetPath": "characters/" + CHAR, "flipX": False,
        "scale": 1.0, "singTime": 8.0, "startingAnimation": "idle", "healthIcon": {"id": CHAR},
        "offsets": [jerald.W // 2 - jerald.FX, jerald.H - jerald.FY], "cameraOffsets": [0, 148],
        "animations": [{"name": n, "prefix": q, "offsets": [0, 0], "frameRate": 24, "looped": False} for n, q in (
            ("idle", "idle"), ("idle-grin", "grin"), ("idle-bruised", "bruised"),
            ("singLEFT", "left"), ("singDOWN", "down"), ("singUP", "up"), ("singRIGHT", "right"))]})
    for e in ("png", "xml"):
        copy(f"images/characters/{PLAYER}.{e}", f"images/characters/{PLAYER}.{e}")
    copy(f"images/icons/{PLAYER}.png", f"images/icons/icon-{PLAYER}.png")
    js(p("data", "characters", PLAYER + ".json"), {
        "version": "1.0.0", "name": "Marvin", "renderType": "sparrow", "assetPath": "characters/" + PLAYER, "flipX": True,
        "scale": 1.0, "singTime": 8.0, "startingAnimation": "idle", "healthIcon": {"id": PLAYER, "flipX": True}, "offsets": [0, 0], "cameraOffsets": [0, 0],
        "animations": [{"name": n, "prefix": q, "offsets": [0, 0], "frameRate": 24, "looped": False} for n, q in build.PLAYER_ANIMS]})
    for f in ("sky", "floor"):
        copy(f"images/stages/{STAGE}/{f}.png", f"images/stages/{STAGE}/{f}.png")
    prop = lambda n, y, z, sc: {"name": n, "assetPath": f"stages/{STAGE}/{n}", "position": [-660, y], "zIndex": z, "scroll": [sc, sc],
                                "scale": [1, 1], "isPixel": False, "danceEvery": 0, "animType": "sparrow", "animations": []}
    js(p("data", "stages", STAGE + ".json"), {
        "version": "1.0.2", "name": "Red Void", "cameraZoom": .85, "props": [prop("sky", -420, 0, .4), prop("floor", 740, 10, 1)],
        "characters": {"bf": {"position": [975, 862], "zIndex": 300, "cameraOffsets": [-120, -110]},
                       "dad": {"position": [305, 862], "zIndex": 200, "cameraOffsets": [150, -110]},
                       "gf": {"position": [640, 800], "zIndex": 100, "cameraOffsets": [0, 0]}}})
    t = Image.new("RGBA", (430, 100))
    from PIL import ImageDraw, ImageFont
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 66)
    ImageDraw.Draw(t).text((215, 50), "WEEK 1", font=f, fill="#fff", anchor="mm")
    t.save(p("images", "storymenu", "titles", "aethos.png"))
    js(p("data", "levels", "aethos.json"), {"version": "1.0.0", "name": "WRETCHED JERALD", "titleAsset": "storymenu/titles/aethos",
                                            "props": [], "background": "#3A0A12", "visible": True, "songs": [SONG]})
    hx = open(os.path.join(build.HERE, "song.hxc"), encoding="utf-8").read()
    for k, v in (("GRIN", beats["grin"]), ("QUIET", beats["quiet"]), ("SCARE", beats["drop"] - 4), ("DROP", beats["drop"]), ("OUTRO", beats["outro"])):
        hx = hx.replace(f"__{k}__", str(v))
    assert not re.search(r"__[A-Z]+__", hx)
    build.write(p("scripts", "songs", SONG + ".hxc"), hx)
    Image.open(p("images", "icons", f"icon-{CHAR}.png")).crop((0, 0, 150, 150)).save(p("_polymod_icon.png"))
    js(p("_polymod_meta.json"), {"title": "Aethos (working title)", "description": "Test build: one song, placeholder music and stage.",
                                 "contributors": [{"name": "Aethos team"}], "api_version": "0.8.0", "mod_version": "0.1.0", "license": "All rights reserved"})
    # The game refuses mods whose api_version isn't for its own version (0.8 here). Unzip before installing: the folder goes in mods/.
    meta = json.load(open(p("_polymod_meta.json")))
    for tag, api in (("App", "0.8.0"),):
        out = os.path.join(build.PRIV, f"Aethos-Test-{tag}.zip")
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for base, _, fs in os.walk(MOD):
                for n in sorted(fs):
                    if n != "_polymod_meta.json":
                        z.write(os.path.join(base, n), os.path.relpath(os.path.join(base, n), MOD))
            z.writestr("_polymod_meta.json", json.dumps({**meta, "api_version": api}, indent=2))
        print(os.path.basename(out), os.path.getsize(out) // 1024, "KB")

if __name__ == "__main__":
    main()
