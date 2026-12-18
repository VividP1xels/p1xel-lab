"""Sleepless menus and the two "other Boyfriend" sprite sheets.

Everything here starts from Codename Engine's own assets (Boyfriend's sheet,
the main-menu buttons, "Press Enter", the bold menu font) so the art style and
the font stay FNF's, and is then re-graded into the mod's analog-horror look:
  - bf-shadow: a near-black Boyfriend whose eyes and teeth glow cold blue
  - bf-double: a grey, washed-out Boyfriend with blood-red hair and eyes
  - menu backgrounds made from the house rooms, VHS-graded
  - buttons / Press Enter recoloured bone-white and blood-red
  - a SLEEPLESS logo spelled in the bold menu font, with a beat bump
  - a quiet music-box menu theme (music/freakyMenu.ogg)
  - title-screen intro text, and state scripts that put the VHS shader and an
    on-screen tape display over every menu

The engine checkout is read from fnf-mods/.cache/CodenameEngine (cloned on
first use).
"""
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ENGINE = os.path.join(ROOT, ".cache", "CodenameEngine")
EA = os.path.join(ENGINE, "assets")


def engine():
    if not os.path.isdir(EA):
        os.makedirs(os.path.dirname(ENGINE), exist_ok=True)
        subprocess.run(["git", "clone", "-q", "--depth", "1",
                        "https://github.com/CodenameCrew/CodenameEngine.git", ENGINE], check=True)
    return EA


def load(path):
    im = Image.open(os.path.join(engine(), path)).convert("RGBA")
    a = np.asarray(im).astype(np.float32) / 255
    return a


def save(a, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(path, optimize=True)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def channels(a):
    rgb, al = a[..., :3], a[..., 3]
    L = rgb @ np.array([0.3, 0.59, 0.11], np.float32)
    sat = rgb.max(-1) - rgb.min(-1)
    return rgb, al, L, sat


def head_mask(shape, xml):
    """Top part of every frame of a Sparrow sheet (where the face is)."""
    import re
    h = np.zeros(shape, bool)
    for st in re.finditer(r'<SubTexture[^>]*>', xml):
        g = dict(re.findall(r'(\w+)="([^"]*)"', st.group(0)))
        x, y, w, hh = (int(g[k]) for k in ("x", "y", "width", "height"))
        fy = -int(g.get("frameY", 0))
        fh = int(g.get("frameHeight", hh))
        top = max(0, int(fh * 0.12) - fy)
        bot = max(0, int(fh * 0.5) - fy)
        h[y + top:y + min(hh, bot), x:x + w] = True
    return h


def eye_mask(a, region):
    """Boyfriend's eyes are solid black ovals: small, compact dark blobs in the
    face area that don't touch the (much bigger, thin) outline network."""
    rgb, al, L, sat = channels(a)
    m = (L < 0.12) & (al > 0.6) & region
    # thin outline strokes vanish under an erosion, the thick eye ovals don't
    m = ndimage.binary_opening(m, structure=np.ones((3, 3)), iterations=4)
    lab, n = ndimage.label(m)
    if n == 0:
        return np.zeros(L.shape, np.float32)
    idx = np.arange(1, n + 1)
    area = ndimage.sum(m, lab, idx)
    keep = np.zeros(n + 1, bool)
    for i, sl in enumerate(ndimage.find_objects(lab)):
        if sl is None or not (80 <= area[i] <= 3000):
            continue
        hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if area[i] / (hh * ww) > 0.45 and 0.25 < ww / hh < 1.3:      # filled, upright oval
            keep[i + 1] = True
    out = keep[lab]
    core = ndimage.binary_erosion(out, iterations=2)
    return ndimage.gaussian_filter(core.astype(np.float32), 1.2)


def blues(a):
    rgb, al, L, sat = channels(a)
    return np.clip((rgb[..., 2] - np.maximum(rgb[..., 0], rgb[..., 1])) * 3, 0, 1)


# ---------------------------------------------------------------- characters
def shadow_sheet(a, region):
    rgb, al, L, sat = channels(a)
    eyes = eye_mask(a, region)
    lo, hi = np.array([0.02, 0.018, 0.04]), np.array([0.2, 0.18, 0.34])
    body = lo + (hi - lo) * (L ** 1.6)[..., None]
    glow = np.array([0.72, 0.82, 1.0])
    out = body * (1 - eyes[..., None]) + glow * eyes[..., None]
    return np.dstack([out, al])


def double_sheet(a, region):
    rgb, al, L, sat = channels(a)
    eyes = eye_mask(a, region)
    b = blues(a)
    grey = np.stack([L * 0.86, L * 0.95, L], -1) ** 1.45
    grey *= (1 - (1 - smooth(0.03, 0.16, L)) * 0.85)[..., None]
    red = np.array([0.62, 0.03, 0.05]) * (0.35 + L[..., None])
    out = grey * (1 - b[..., None]) + red * b[..., None]
    out = out * (1 - eyes[..., None]) + np.array([1.0, 0.16, 0.18]) * eyes[..., None]
    return np.dstack([out, al])


def build_characters(mod):
    a = load("images/characters/bf.png")
    xml = open(os.path.join(EA, "images", "characters", "bf.xml"), encoding="utf-8-sig").read()
    region = head_mask(a.shape[:2], xml)
    for name, fn in (("bf-shadow", shadow_sheet), ("bf-double", double_sheet)):
        save(fn(a, region), os.path.join(mod, "images", "characters", f"{name}.png"))
        with open(os.path.join(mod, "images", "characters", f"{name}.xml"), "w", encoding="utf-8") as f:
            f.write(xml.replace('imagePath="bf.png"', f'imagePath="{name}.png"'))
    # a small preview strip of the idle pose for the README / checking
    return a


# ---------------------------------------------------------------- recolour of FNF menu art
def horror_grade(a, lift=0.0):
    """Bone-white where the art is light/unsaturated, blood-red where it was coloured."""
    rgb, al, L, sat = channels(a)
    L = np.clip(L * (1 + lift) + lift * 0.25, 0, 1)
    bone = np.stack([L * 0.95, L * 0.92, L * 0.88], -1)
    red = np.stack([0.12 + 0.88 * L, 0.03 + 0.1 * L, 0.05 + 0.1 * L], -1)
    k = smooth(0.15, 0.45, sat)[..., None]
    return np.dstack([bone * (1 - k) + red * k, al])


def build_buttons(mod):
    for name in ("story mode", "freeplay", "options", "credits", "donate"):
        src = f"images/menus/mainmenu/{name}"
        if not os.path.exists(os.path.join(EA, src + ".png")):
            continue
        save(horror_grade(load(src + ".png")), os.path.join(mod, src + ".png"))
        with open(os.path.join(EA, src + ".xml"), encoding="utf-8-sig") as f:
            xml = f.read()
        with open(os.path.join(mod, src + ".xml"), "w", encoding="utf-8") as f:
            f.write(xml)
    src = "images/menus/titlescreen/titleEnter"
    save(horror_grade(load(src + ".png"), lift=0.9), os.path.join(mod, src + ".png"))
    with open(os.path.join(EA, src + ".xml"), encoding="utf-8-sig") as f:
        xml = f.read()
    with open(os.path.join(mod, src + ".xml"), "w", encoding="utf-8") as f:
        f.write(xml)


# ---------------------------------------------------------------- logo in the bold menu font
def glyphs():
    import xml.etree.ElementTree as ET
    sheet = Image.open(os.path.join(EA, "images", "menus", "alphabet-bold.png")).convert("RGBA")
    root = ET.parse(os.path.join(EA, "images", "menus", "alphabet-bold.xml")).getroot()
    out = {}
    for st in root.iter("SubTexture"):
        n = st.get("name")
        if not n.startswith("character-") or not n.endswith("0000"):
            continue
        key = n[len("character-"):-4]
        x, y, w, h = (int(st.get(k)) for k in ("x", "y", "width", "height"))
        fx, fy = -int(st.get("frameX", 0)), -int(st.get("frameY", 0))
        fw, fh = int(st.get("frameWidth", w)), int(st.get("frameHeight", h))
        g = Image.new("RGBA", (fw, fh))
        g.paste(sheet.crop((x, y, x + w, y + h)), (fx, fy))
        out[key] = g
    return out


def word(text, g, gap=-4):
    tiles = [g[c.lower()] for c in text]
    h = max(t.height for t in tiles)
    w = sum(t.width for t in tiles) + gap * (len(tiles) - 1)
    im = Image.new("RGBA", (w, h))
    x = 0
    for t in tiles:
        im.alpha_composite(t, (x, h - t.height))
        x += t.width + gap
    return im


def build_logo(mod):
    g = glyphs()
    top = word("SLEEPLESS", g)
    top = top.resize((int(top.width * 1.75), int(top.height * 1.75)), Image.LANCZOS)
    a = horror_grade(np.asarray(top).astype(np.float32) / 255)
    # bone-white letters; the bold font's own outline stays black
    logo = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "RGBA")
    W, H = logo.width + 120, logo.height + 90
    base = Image.new("RGBA", (W, H))
    for dx, col in ((-7, (255, 20, 40)), (7, (40, 210, 255))):
        ghost = Image.new("RGBA", logo.size, col + (0,))
        ghost.putalpha(logo.getchannel("A").point(lambda v: int(v * 0.55)))
        base.alpha_composite(ghost, (60 + dx, 45))
    base.alpha_composite(logo, (60, 45))
    # a thin tracking line through the word, like a worn tape
    d = ImageDraw.Draw(base)
    d.rectangle((40, H // 2 + 6, W - 40, H // 2 + 9), fill=(235, 235, 235, 70))

    frames = []
    for k in range(14):
        s = 1 + 0.06 * math.exp(-k / 2.5)
        f = base.resize((int(W * s), int(H * s)), Image.LANCZOS)
        c = Image.new("RGBA", (int(W * 1.07), int(H * 1.07)))
        c.alpha_composite(f, ((c.width - f.width) // 2, (c.height - f.height) // 2))
        frames.append(c)
    fw, fh = frames[0].size
    cols = 2
    rows = math.ceil(len(frames) / cols)
    sheet = Image.new("RGBA", (fw * cols, fh * rows))
    sub = []
    for i, f in enumerate(frames):
        x, y = (i % cols) * fw, (i // cols) * fh
        sheet.alpha_composite(f, (x, y))
        sub.append(f'\t<SubTexture name="logo bumpin{i:04d}" x="{x}" y="{y}" width="{fw}" height="{fh}"/>')
    out = os.path.join(mod, "images", "menus", "titlescreen")
    os.makedirs(out, exist_ok=True)
    sheet.save(os.path.join(out, "logo.png"), optimize=True)
    with open(os.path.join(out, "logo.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n<TextureAtlas imagePath="logo.png">\n' + "\n".join(sub) + "\n</TextureAtlas>\n")
    return fw, fh


# ---------------------------------------------------------------- backgrounds
def vhs_grade(img, tint=(1.0, 1.0, 1.0), desat=0.35, gain=1.0):
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255
    L = a @ np.array([0.3, 0.59, 0.11], np.float32)
    a = a * (1 - desat) + L[..., None] * desat
    a = a * np.array(tint) * gain
    h, w = L.shape
    yy, xx = np.mgrid[0:h, 0:w]
    v = ((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2)
    a *= (1.05 - v * 1.4)[..., None]
    a[::3] *= 0.9                                   # baked-in scanlines
    rng = np.random.default_rng(4)
    a += (rng.random((h, w, 1)) - 0.5) * 0.035
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "RGB")


def room_crop(mod, room, box):
    im = Image.open(os.path.join(mod, "images", "stages", room, "room.png")).convert("RGB")
    return im.crop(box).resize((1286, 730), Image.LANCZOS)


def build_backgrounds(mod):
    out = os.path.join(mod, "images", "menus")
    living = room_crop(mod, "living-room", (300, 150, 2500, 1400))
    hall = room_crop(mod, "hallway", (300, 150, 2500, 1400))
    bed = room_crop(mod, "bedroom", (300, 150, 2500, 1400))
    vhs_grade(living, (0.9, 0.95, 1.05), 0.3, 0.85).save(os.path.join(out, "menuBG.png"), optimize=True)
    # freeplay tints this one with each song's colour, the main menu flashes it red
    g = vhs_grade(hall, desat=1.0, gain=1.25)
    g.convert("L").convert("RGB").save(os.path.join(out, "menuDesat.png"), optimize=True)
    vhs_grade(bed, (0.75, 0.85, 1.2), 0.3, 0.9).save(os.path.join(out, "menuBGBlue.png"), optimize=True)
    vhs_grade(living, (1.25, 0.55, 0.6), 0.5, 0.8).save(os.path.join(out, "menuBGMagenta.png"), optimize=True)


# ---------------------------------------------------------------- title screen
TITLE_XML = """<!DOCTYPE codename-titlestate >
<titlestate>
	<sprites folder="menus/titlescreen">
		<sprite name="logo" sprite="logo" x="{lx}" y="10" beatInterval="1"/>
	</sprites>
	<sprites folder="characters">
		<sprite name="shadow" sprite="bf-shadow" x="150" y="250" scale="0.85" flipX="true" beatInterval="1">
			<anim name="idle" anim="BF idle dance" fps="24" loop="false"/>
		</sprite>
		<sprite name="tv" sprite="tv" x="760" y="150" scale="0.82" beatInterval="1">
			<anim name="idle" anim="idle" fps="24" loop="false"/>
		</sprite>
	</sprites>

	<intro length="16">
		<text beat="1">
			<line text="you got home" />
		</text>
		<text beat="3">
			<line text="you got home" />
			<line text="around midnight" />
		</text>
		<text beat="4" />

		<text beat="5">
			<line text="the movie" />
			<line text="ran long" />
		</text>
		<text beat="7">
			<line text="the movie" />
			<line text="ran long" />
			<line text="lights out" />
		</text>
		<text beat="8" />

		<text beat="9">
			<introtext line="1" />
		</text>
		<text beat="11">
			<introtext line="1" />
			<introtext line="2" />
		</text>
		<text beat="12" />

		<text beat="13">
			<line text="dont" />
		</text>
		<text beat="14">
			<line text="dont" />
			<line text="fall" />
		</text>
		<text beat="15">
			<line text="dont" />
			<line text="fall" />
			<line text="asleep" />
		</text>
	</intro>
</titlestate>
"""

INTRO_TEXT = """did you hear that--its just the house settling
somebody knocked--nobody is there
the tv turned itself on--you unplugged it
check the hallway--dont check the hallway
your reflection blinked--you didnt
three thirty three--wide awake
footsteps upstairs--you live alone
rewind the tape--it already ended
go back to bed--its waiting there
"""


# ---------------------------------------------------------------- menu theme
def build_music(mod):
    import music
    bpm = 84
    spb = 60 / bpm
    bars = 16
    length = bars * 4 * spb
    bus = music.Bus(length)
    # E minor, a slow falling progression
    prog = [[52, 55, 59], [48, 52, 55], [45, 48, 52], [47, 51, 54]]
    for b in range(bars):
        chord = prog[(b // 2) % 4]
        if b % 2 == 0:
            bus.add(b * 4 * spb, music.pad(chord, 8 * spb + 1.5), 0.32)
        for beat in range(4):
            bus.add((b * 4 + beat) * spb, music.tick(), 0.18 if beat % 2 else 0.28, 0.4)
    bus.add(0, music.drone([40, 47], length + 2), 0.35)
    # a music box melody that loses its place
    mel = [76, 74, 71, 74, 72, 71, 67, 69, 71, None, 67, 66, 64, None, 66, 67,
           76, 74, 71, 74, 72, 71, 67, 69, 71, 72, 71, 69, 67, None, 64, None]
    for i, m in enumerate(mel * 2):
        if m is None:
            continue
        t = i * 2 * spb
        if t >= length:
            break
        detune = 0.25 if (i % 11 == 7) else 0
        bus.add(t, music.bell(m - detune, 2.5), 0.22, -0.2 + 0.4 * ((i * 7) % 5) / 4)
    bus.add(5 * 4 * spb + 1.2, music.creak(1.6), 0.25, -0.6)
    bus.add(11 * 4 * spb + 2.4, music.knock(), 0.35, 0.7)
    bus.add(13 * 4 * spb, music.whisper(1.8), 0.2, -0.3)
    x = music.reverb(bus.x, 2.6, 0.32)
    n = int(length * music.SR)
    tail = x[n:n + int(2 * music.SR)]
    x = x[:n].copy()
    x[: len(tail)] += tail                         # wrap the reverb tail so the loop is seamless
    music.warble(x, 0, n, 0.4)
    music.save_ogg(x, os.path.join(mod, "music", "freakyMenu.ogg"), 0.8)
    with open(os.path.join(mod, "music", "freakyMenu.ini"), "w", newline="\n") as f:
        f.write(f"; Sleepless menu theme\nBPM = {bpm}\n")


# ---------------------------------------------------------------- state scripts
STATE_SCRIPT = """// Sleepless: the menus are a tape playing back.
import flixel.text.FlxText;

var vhs = null;
var osdCam;
var osdPlay;
var osdTime;
var t = 0.0;

function txt(x, y, size, s) {
	var f = new FlxText(x, y, 0, s, size);
	f.setFormat(Paths.font("vcr.ttf"), size, 0xFFEFEFEF);
	f.cameras = [osdCam];
	add(f);
	return f;
}

function postCreate() {
	if (Options.gameplayShaders) {
		vhs = new CustomShader("sl-vhs");
		vhs.iTime = 0;
		vhs.amount = __AMOUNT__;
		FlxG.camera.addShader(vhs);
	}
	osdCam = new FlxCamera();
	osdCam.bgColor = 0;
	FlxG.cameras.add(osdCam, false);
	osdPlay = txt(40, 24, 30, "PLAY >");
	osdTime = txt(FlxG.width - 260, FlxG.height - 52, 26, "SP 0:00:00");
	txt(FlxG.width - 260, 24, 26, "__LABEL__");
__EXTRA__
}

function update(elapsed) {
	t += elapsed;
	if (vhs != null) vhs.iTime = t;
	osdPlay.text = (Std.int(t * 2) % 2 == 0) ? "PLAY >" : "PLAY";
	var s = Std.int(t);
	osdTime.text = "SP " + Std.int(s / 3600) + ":" + StringTools.lpad(Std.string(Std.int(s / 60) % 60), "0", 2) + ":" + StringTools.lpad(Std.string(s % 60), "0", 2);
}
"""

STATES = {
    "TitleState": ("CH 03", "0.55", ""),
    "MainMenuState": ("MENU", "0.35", "\ttry { magenta.color = 0xFF8A1420; } catch (e:Dynamic) {}"),
    "FreeplayState": ("TAPES", "0.3", ""),
    "StoryMenuState": ("OCT 31 1998", "0.3", ""),
}


def build_scripts(mod, logo_w):
    def w(path, text):
        full = os.path.join(mod, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", newline="\n", encoding="utf-8") as f:
            f.write(text)
    w("data/titlescreen/titlescreen.xml", TITLE_XML.format(lx=max(-40, 400 - logo_w // 2)))
    w("data/titlescreen/introText.txt", INTRO_TEXT)
    for state, (label, amount, extra) in STATES.items():
        w(f"data/states/{state}.hx", STATE_SCRIPT.replace("__LABEL__", label)
          .replace("__AMOUNT__", amount).replace("__EXTRA__", extra))


MODPACK = """[Common]
NAME="Sleepless"
DESCRIPTION="You came home, watched a long movie and went to bed. Something in the house is still awake. An analog-horror Boyfriend mod."
AUTHOR=""
VERSION="1.0.0"
API_VERSION=3
DOWNLOAD_LINK=""

[Flags]
DISABLE_WARNING_SCREEN=true
DISABLE_LANGUAGES=true
"""


def build(mod):
    engine()
    print("menus: characters...")
    build_characters(mod)
    print("menus: buttons, logo, backgrounds...")
    build_buttons(mod)
    fw, fh = build_logo(mod)
    build_backgrounds(mod)
    print("menus: music...")
    build_music(mod)
    build_scripts(mod, fw)
    os.makedirs(os.path.join(mod, "data", "config"), exist_ok=True)
    with open(os.path.join(mod, "data", "config", "modpack.ini"), "w", newline="\n") as f:
        f.write(MODPACK)
