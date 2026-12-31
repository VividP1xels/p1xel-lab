#!/usr/bin/env python3
"""Builds the "Sleepless" mod for Codename Engine and zips it.

Needs Python 3, numpy, scipy, Pillow and ffmpeg (with libvorbis).
Run:  python3 fnf-mods/tools/sleepless/build.py
Out:  fnf-mods/Sleepless/ and fnf-mods/Sleepless.zip
"""
import json
import os
import shutil
import sys
import zipfile
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import menus      # noqa: E402
import music      # noqa: E402
import rooms      # noqa: E402
import scripts    # noqa: E402
import shadowbf      # noqa: E402
import shadowsprite  # noqa: E402
import songs      # noqa: E402
import tv         # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
MOD = os.path.join(ROOT, "Sleepless")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def p(*parts):
    path = os.path.join(MOD, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


# ---------------------------------------------------------------- atlas
def pack(frames, image_name, max_w=4096, pad=2):
    """frames: [(name, PIL image)] all the same canvas size. Trims each frame
    and writes Sparrow frameX/frameY so offsets stay identical."""
    trimmed = []
    for name, im in frames:
        bbox = im.getbbox() or (0, 0, 1, 1)
        trimmed.append((name, im.crop(bbox), bbox, im.size, id(im)))
    # frames that are the very same image share one spot on the sheet
    x = y = row_h = 0
    places, seen = [], {}
    for name, im, bbox, size, key in trimmed:
        if key in seen:
            places.append(seen[key])
            continue
        if x + im.width > max_w:
            x, y, row_h = 0, y + row_h + pad, 0
        places.append((x, y))
        seen[key] = (x, y)
        x += im.width + pad
        row_h = max(row_h, im.height)
    trimmed = [t[:4] for t in trimmed]
    sheet = Image.new("RGBA", (max_w, y + row_h), (0, 0, 0, 0))
    xml = ['<?xml version="1.0" encoding="utf-8"?>', f'<TextureAtlas imagePath="{image_name}.png">']
    for (name, im, bbox, size), (px, py) in zip(trimmed, places):
        sheet.paste(im, (px, py))
        xml.append(f'\t<SubTexture name="{name}" x="{px}" y="{py}" width="{im.width}" height="{im.height}" '
                   f'frameX="{-bbox[0]}" frameY="{-bbox[1]}" frameWidth="{size[0]}" frameHeight="{size[1]}"/>')
    xml.append("</TextureAtlas>")
    sheet = sheet.crop((0, 0, max(px + im.width for (_, im, _, _), (px, _) in zip(trimmed, places)), sheet.height))
    return sheet, "\n".join(xml) + "\n"


def _tv_frame(args):
    name, i, pose, seed = args
    return f"{name}{i:04d}", tv.draw_tv(pose, seed=seed)


# ---------------------------------------------------------------- characters
def build_characters():
    print("drawing the TV...")
    with Pool() as pool:
        frames = pool.map(_tv_frame, tv.frame_list())
    sheet, xml = pack(frames, "tv")
    sheet.save(p("images", "characters", "tv.png"))
    write(p("images", "characters", "tv.xml"), xml)
    tv.icons().save(p("images", "icons", "tv.png"))
    y = 765 - tv.GROUND
    write(p("data", "characters", "tv.xml"), f"""<!DOCTYPE codename-engine-character>
<character x="40" y="{y}" sprite="tv" icon="tv" color="#5A8296" holdTime="4" camx="160" camy="60">
	<anim name="idle" anim="idle" x="0" y="0" fps="24" loop="false"/>
	<anim name="singLEFT" anim="left" x="0" y="0" fps="24" loop="false"/>
	<anim name="singDOWN" anim="down" x="0" y="0" fps="24" loop="false"/>
	<anim name="singUP" anim="up" x="0" y="0" fps="24" loop="false"/>
	<anim name="singRIGHT" anim="right" x="0" y="0" fps="24" loop="false"/>
</character>
""")
    # Shadow and double have their own sheets, drawn from Boyfriend's poses by
    # shadowsprite.py (padded for smoke); the song scripts add the moving shaders.
    print("drawing Shadow BF and Distorted BF...")
    menus.engine()
    shadowsprite.build(os.path.join(MOD, "images"), pack)        # Distorted BF
    shadowbf.build(os.path.join(MOD, "images"), pack)            # Shadow BF, drawn from scratch
    # Boyfriend's own frame is 411x412 at (0, 350) from the stage point. The new
    # sheets are padded (and Shadow BF is also scaled), so place them so the feet
    # and the middle stay where Boyfriend's would be.
    # Boyfriend's own frame is 411x412 at (0, 350) from the stage point, feet at
    # about (205, 762). Place both so their feet land there.
    P, PT = shadowsprite.PAD, shadowsprite.PAD_TOP
    # Distorted BF: Boyfriend's poses, padded
    # Codename mirrors the x offset of a player-type character standing on the
    # opponent's side, so x is negated; the camera aims from the frame's middle
    # plus x/y, so camx/camy bring it back to (470, 500) in the world.
    def cam(x, y, w, h):
        return round(470 - (100 + w / 2 + 150 + x)), round(500 - (100 + h / 2 - 100 + y))
    x, y = P, 350 - PT
    camx, camy = cam(x, y, 411 + 2 * P, 412 + PT + shadowsprite.PAD_BOTTOM)
    anims = [f'\t<anim name="{a}" anim="{pre}" x="{ox}" y="{oy}" fps="24" loop="false"/>'
             for a, pre, ox, oy in shadowsprite.CNE_ANIMS]
    write(p("data", "characters", "bf-double.xml"), f"""<!DOCTYPE codename-engine-character>
<character x="{x}" y="{y}" sprite="bf-double" flipX="true" isPlayer="true" icon="bf-double" color="#8A9AA0" camx="{camx}" camy="{camy}">
""" + "\n".join(anims) + """
</character>
""")
    # Shadow BF: his own drawing, one fixed rig, so no per-animation offsets
    x = round(shadowbf.FEET_MIRRORED_X - 205)
    y = round(762 - shadowbf.FEET_Y)
    camx, camy = cam(x, y, shadowbf.W, shadowbf.H)
    anims = [f'\t<anim name="{a}" anim="{pre}" x="0" y="0" fps="24" loop="false"/>'
             for a, pre, _, _ in shadowsprite.CNE_ANIMS]
    anims.append('\t<anim name="swing" anim="BF swing" x="0" y="0" fps="18" loop="false"/>')
    write(p("data", "characters", "bf-shadow.xml"), f"""<!DOCTYPE codename-engine-character>
<character x="{x}" y="{y}" sprite="bf-shadow" flipX="true" isPlayer="true" icon="bf-shadow" color="#1E1A2E" camx="{camx}" camy="{camy}">
""" + "\n".join(anims) + """
</character>
""")


# ---------------------------------------------------------------- stages
def build_stages():
    print("drawing the house...")
    lamp = rooms.build(os.path.join(MOD, "images"))
    stage = lambda name, zoom, extra, cam: write(p("data", "stages", f"{name}.xml"), f"""<!DOCTYPE codename-engine-stage>
<stage zoom="{zoom}" name="{name}" folder="stages/{name}/" startCamPosX="{cam[0]}" startCamPosY="{cam[1]}">
	<sprite name="room" x="-750" y="-350" sprite="room" scroll="1"/>
	<dad/>
	<boyfriend/>
{extra}</stage>
""")
    stage("living-room", 0.85, """	<sprite name="tvglow" x="-364" y="-35" sprite="tvglow" scroll="1"/>
	<sprite name="lampglow" x="1320" y="-190" sprite="lampglow" scroll="1"/>
""", (640, 450))
    stage("bedroom", 0.85, """	<sprite name="doorglow" x="-80" y="-140" sprite="doorglow" scroll="1"/>
	<sprite name="moonbeam" x="780" y="250" sprite="moonbeam" scroll="1"/>
""", (640, 450))
    lx, ly = lamp["hallway"]
    stage("hallway", 0.85, f"""	<sprite name="lamplight" x="{int(lx - 800)}" y="{int(ly)}" sprite="lamplight" scroll="1"/>
""", (640, 450))
    lf = songs.late_feature()
    off = next(s for s in lf.sections if s.get("tv_off"))
    tv_off_beat = (off["start"] + 1) * 4 + 2
    for name, code in scripts.STAGE_SCRIPTS.items():
        write(p("data", "stages", f"{name}.hx"), code.replace("__TVOFF__", str(tv_off_beat)))


# ---------------------------------------------------------------- songs
SONG_INFO = {
    "late-feature": dict(stage="living-room", opp="tv", mode="tv", icon="tv", color="#5A8296",
                         clock=23 * 3600 + 2 * 60, speeds=(1.7, 2.1, 2.5)),
    "cant-sleep": dict(stage="bedroom", opp="bf-shadow", mode="shadow", icon="bf-shadow", color="#1E1A2E",
                       clock=1 * 3600 + 13 * 60, speeds=(1.8, 2.3, 2.7)),
    "reflection": dict(stage="hallway", opp="bf-double", mode="doppel", icon="bf-double", color="#6E2026",
                       clock=3 * 3600 + 33 * 60, speeds=(2.0, 2.6, 3.1)),
}


def build_song(make):
    s = make()
    info = SONG_INFO[s.folder]
    print(f"writing {s.title} ({s.length():.0f}s)...")
    write(p("songs", s.folder, "meta.json"), json.dumps({
        "displayName": s.title, "bpm": float(s.bpm), "icon": info["icon"], "color": info["color"],
        "difficulties": ["easy", "normal", "hard"], "coopAllowed": True, "opponentModeAllowed": True, "needsVoices": True,
    }, indent="\t") + "\n")
    counts = {}
    for diff, speed in zip(("easy", "normal", "hard"), info["speeds"]):
        chart = music.build_chart(s, diff, speed, info["opp"], info["stage"])
        chart["strumLines"] = chart["strumLines"][:2]          # nobody on the speakers tonight
        counts[diff] = len(chart["strumLines"][1]["notes"])
        write(p("songs", s.folder, "charts", f"{diff}.json"), json.dumps(chart, indent="\t") + "\n")
    write(p("songs", s.folder, "scripts", "sleepless.hx"),
          scripts.song_script(s, info["mode"], info["clock"], "OCT 31 1998"))
    music.save_ogg(s.render_inst(), p("songs", s.folder, "song", "Inst.ogg"))
    music.save_ogg(s.render_voices(), p("songs", s.folder, "song", "Voices.ogg"), 0.85)
    return s.title, s.length(), counts


# ---------------------------------------------------------------- menus
def build_menus(titles):
    for name, code in scripts.SHADERS.items():
        write(p("shaders", f"{name}.frag"), code)
    music.save_ogg(music.thunk(), p("sounds", "sl-thunk.ogg"), 0.95)
    write(p("data", "weeks", "weeks", "sleepless.xml"), """<!DOCTYPE codename-engine-week>
<week name="SLEEPLESS" chars=",bf," sprite="sleepless" bgColor="#16121F">
	<song>late-feature</song>
	<song>cant-sleep</song>
	<song>reflection</song>
</week>
""")
    f = ImageFont.truetype(FONT, 96)
    w, h = 720, 130
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for dx, col in ((-5, (255, 30, 40, 200)), (5, (40, 220, 255, 200)), (0, (240, 240, 240, 255))):
        ImageDraw.Draw(img).text((20 + dx, 6), "SLEEPLESS", font=f, fill=col)
    img.save(p("images", "menus", "storymenu", "weeks", "sleepless.png"))


def zip_mod():
    out = os.path.join(ROOT, "Sleepless.zip")
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _, files in os.walk(MOD):
            for fn in sorted(files):
                full = os.path.join(base, fn)
                # data/, songs/... at the zip's root: the engine can load the zip
                # as-is from mods/, and "Extract All" makes a working folder
                z.write(full, os.path.relpath(full, MOD))
    return out


def rebuild_voices():
    """Re-sing Voices.ogg for every song in the built mod and re-zip it, leaving
    everything else (art, charts, scripts, Inst.ogg) exactly as it is."""
    for make in songs.SONGS:
        s = make()
        print(f"re-singing {s.title}...")
        music.save_ogg(s.render_voices(), p("songs", s.folder, "song", "Voices.ogg"), 0.85)
    out = zip_mod()
    print(f"zip: {out} ({os.path.getsize(out) / 1e6:.1f} MB)")


def rebuild_menus():
    """Menus, characters, shaders, week and song scripts; the songs' audio and
    charts are left exactly as they are."""
    titles = []
    for make in songs.SONGS:
        s = make()
        info = SONG_INFO[s.folder]
        titles.append(s.title)
        write(p("songs", s.folder, "scripts", "sleepless.hx"),
              scripts.song_script(s, info["mode"], info["clock"], "OCT 31 1998"))
    build_characters()
    build_stages()
    build_menus(titles)
    menus.build(MOD)
    out = zip_mod()
    print(f"zip: {out} ({os.path.getsize(out) / 1e6:.1f} MB)")


def main():
    if "--voices" in sys.argv:
        return rebuild_voices()
    if "--menus" in sys.argv:
        return rebuild_menus()
    if os.path.isdir(MOD):
        shutil.rmtree(MOD)
    build_characters()
    build_stages()
    results = [build_song(m) for m in songs.SONGS]
    build_menus([r[0] for r in results])
    menus.build(MOD)
    out = zip_mod()
    for title, length, counts in results:
        print(f"  {title:14s} {int(length // 60)}:{int(length % 60):02d}  player notes {counts}")
    print(f"zip: {out} ({os.path.getsize(out) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
