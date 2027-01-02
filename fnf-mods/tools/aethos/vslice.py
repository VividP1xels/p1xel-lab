#!/usr/bin/env python3
"""Official FNF app (V-Slice, API 0.8.x; Android, iOS, PC) version of the Codename
build made by build.py. Output: fnf-mods/aethos-private/Aethos-Test-App.zip;
unzip and put the folder in the game's mods folder.

Run:  python3 fnf-mods/tools/aethos/vslice.py
"""
import json
import os
import re
import shutil
import zipfile

from PIL import Image

import build
import track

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


def main():
    shutil.rmtree(MOD, ignore_errors=True)
    for c in (CHAR, PLAYER):
        shutil.copy(os.path.join(build.PRIV, "voices", f"Voices-{c}.ogg"), p("songs", SONG, f"Voices-{c}.ogg"))
    s = track.make(build.TITLE, SONG)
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
        "version": "2.2.4", "songName": s.title, "artist": "Aethos team", "charter": "Aethos team", "offsets": {},
        "playData": {"songVariations": [], "difficulties": ["easy", "normal", "hard"],
                     "characters": {"player": PLAYER, "girlfriend": "", "opponent": CHAR, "playerVocals": [PLAYER], "opponentVocals": [CHAR]},
                     "stage": STAGE, "noteStyle": "funkin", "ratings": {"easy": 3, "normal": 5, "hard": 7},
                     "previewStart": int(beats["drop1"] * s.spb * 1000), "previewEnd": int(beats["drop1"] * s.spb * 1000) + 15000},
        "generatedBy": "vslice.py", "timeChanges": [{"t": 0, "b": 0, "bpm": s.bpm, "bt": [4, 4, 4, 4]}]})
    copy("images/aethos-scare.png", "images/aethos-scare.png")
    for f in build.SHADERS:
        copy(f"shaders/{f}.frag", f"shaders/{f}.frag")
    for cid, name in ((CHAR, "Wretched Jerald"), (PLAYER, "Marvin")):
        _, anims, (fx, fy), (cx, cy), _, _ = build.CAST[cid]
        w, h, ax, ay = json.load(open(os.path.join(build.PRIV, cid + ".json")))
        me = cid == PLAYER
        sx, sy = (-120, -110) if me else (150, -110)          # the stage's own camera offsets, below
        for e in ("png", "xml"):
            copy(f"images/characters/{cid}.{e}", f"images/characters/{cid}.{e}")
        copy(f"images/icons/{cid}.png", f"images/icons/icon-{cid}.png")
        js(p("data", "characters", cid + ".json"), {
            "version": "1.0.0", "name": name, "renderType": "sparrow", "assetPath": "characters/" + cid, "flipX": me,
            "scale": 1.0, "singTime": 8.0, "startingAnimation": "idle", "healthIcon": {"id": cid, "flipX": me},
            "offsets": [w // 2 - ax, h - ay], "cameraOffsets": [cx - sx - (fx - ax + w // 2), cy - sy - (fy - ay + h // 2)],
            "animations": [{"name": n, "prefix": q + "0", "offsets": [0, 0], "frameRate": 12, "looped": False} for n, q in anims]})
    for f in [n for n, _ in build.LAYERS] + [n for n, _, _ in build.SHADOWS]:
        copy(f"images/stages/{STAGE}/{f}.png", f"images/stages/{STAGE}/{f}.png")
    prop = lambda n, f, x, y, z, k=1, big=1: {"name": n, "assetPath": f"stages/{STAGE}/{f}", "position": [x, y], "zIndex": z, "scroll": [k, k],
                                "scale": [big, big], "isPixel": False, "danceEvery": 0, "animType": "sparrow", "animations": []}
    js(p("data", "stages", STAGE + ".json"), {
        "version": "1.0.2", "name": "Piano", "cameraZoom": build.ZOOM, "props": [prop(n, n, *build.layer_at(k), i * 5, k, build.layer_scale(n)) for i, (n, k) in enumerate(build.LAYERS)] + [prop(n, n, x, y, 20) for n, x, y in build.SHADOWS],
        "characters": {"bf": {"position": list(build.CAST[PLAYER][2]), "zIndex": 300, "cameraOffsets": [-120, -110]},
                       "dad": {"position": list(build.CAST[CHAR][2]), "zIndex": 200, "cameraOffsets": [150, -110]},
                       "gf": {"position": [640, 800], "zIndex": 100, "cameraOffsets": [0, 0]}}})
    t = Image.new("RGBA", (430, 100))
    from PIL import ImageDraw, ImageFont
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 66)
    ImageDraw.Draw(t).text((215, 50), "WEEK 1", font=f, fill="#fff", anchor="mm")
    t.save(p("images", "storymenu", "titles", "aethos-week-one.png"))
    js(p("data", "levels", "aethos-week-one.json"), {"version": "1.0.0", "name": "WRETCHED JERALD", "titleAsset": "storymenu/titles/aethos-week-one",
                                            "props": [], "background": "#3A0A12", "visible": True, "songs": [SONG]})
    hx = open(os.path.join(build.HERE, "song.hxc"), encoding="utf-8").read()
    for k, v in (("SONG", SONG), ("DROPONE", beats["drop1"]), ("GRIN", beats["grin"]), ("QUIET", beats["quiet"]), ("SCARE", beats["drop"] - 4), ("DROP", beats["drop"]), ("OUTRO", beats["outro"]), ("SLAM", beats["drop"] + 64), ("LAST", beats["drop"] + 96), ("VERSE", beats["verse"]), ("LINES", json.dumps(track.subtitles(s)))):
        hx = hx.replace(f"__{k}__", str(v))
    assert not re.search(r"__[A-Z]+__", hx)
    build.write(p("scripts", "songs", SONG + ".hxc"), hx)
    Image.open(p("images", "icons", f"icon-{CHAR}.png")).crop((0, 0, 150, 150)).save(p("_polymod_icon.png"))
    js(p("_polymod_meta.json"), {"title": "Aethos (working title)", "description": "Test build: one song. " + build.CREDIT,
                                 "contributors": [{"name": "Aethos team"}, {"name": "Credits to whoever made this", "role": "Puppet sprites"}, {"name": "Credits to whoever made them", "role": "Backgrounds"}, {"name": "Carrmay", "role": "Jeffy chromatic"}], "api_version": "0.8.0", "mod_version": "0.5.0", "license": "All rights reserved"})
    copy("CREDITS.txt", "CREDITS.txt")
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
