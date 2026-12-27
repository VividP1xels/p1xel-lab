#!/usr/bin/env python3
"""Port Sleepless to the official Friday Night Funkin' (V-Slice / Polymod),
the format the official FNF Mobile app (Android and iOS) loads mods in.

It reads the Codename Engine build in fnf-mods/Sleepless/ (run build.py
first) and writes fnf-mods/Sleepless-Mobile/Sleepless/, zipped to
fnf-mods/Sleepless-Mobile.zip:

  _polymod_meta.json, _polymod_icon.png   (at the root of the zip, which the
                                           game loads straight from mods/)
  data/songs/<id>/<id>-metadata.json, <id>-chart.json
  songs/<id>/Inst.ogg, Voices-bf.ogg, Voices-<opponent>.ogg
  data/characters/sl-tv.json, sl-shadow.json, sl-double.json
  data/stages/sl-living-room.json, sl-bedroom.json, sl-hallway.json
  data/levels/sleepless.json            (the week, which also fills Freeplay)
  images/...                            (characters, rooms, icons, week title)
  shaders/sl-*.frag
  scripts/songs/<id>.hxc                (VHS, camcorder overlay, cards, scares)
  scripts/stages/sl-*.hxc               (flickering lights)

Formats follow FunkinCrew/Funkin (API 0.8.x): song metadata 2.2.4, chart
2.0.0, characters 1.0.x, stages 1.0.x, levels 1.0.x.

Run:  python3 fnf-mods/tools/sleepless/vslice.py
"""
import json
import math
import os
import shutil
import sys
import zipfile
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import music    # noqa: E402
import scripts  # noqa: E402
import shadowbf  # noqa: E402
import shadowsprite  # noqa: E402
import songs    # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
CNE = os.path.join(ROOT, "Sleepless")
OUT = os.path.join(ROOT, "Sleepless-Mobile")
MOD = os.path.join(OUT, "Sleepless")

API_VERSION = "0.8.0"

# per song: stage, opponent id, Codename stage/character, mode for the script,
# clock at the start, scroll speeds and difficulty ratings
SONG_INFO = {
    "late-feature": dict(stage="sl-living-room", cne_stage="living-room", opp="sl-tv", cne_opp="tv", mode="tv",
                         clock=23 * 3600 + 2 * 60, speeds=(1.6, 2.0, 2.4), ratings=(2, 4, 6)),
    "cant-sleep": dict(stage="sl-bedroom", cne_stage="bedroom", opp="sl-shadow", cne_opp="bf-shadow", mode="shadow",
                       clock=1 * 3600 + 13 * 60, speeds=(1.8, 2.3, 2.7), ratings=(3, 5, 7)),
    "reflection": dict(stage="sl-hallway", cne_stage="hallway", opp="sl-double", cne_opp="bf-double", mode="doppel",
                       clock=3 * 3600 + 33 * 60, speeds=(2.0, 2.6, 3.1), ratings=(4, 6, 9)),
}
DIFFS = ("easy", "normal", "hard")


def p(*parts):
    path = os.path.join(MOD, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def write(path, text):
    with open(path, "w", newline="\n", encoding="utf-8") as f:
        f.write(text)


def write_json(path, obj):
    write(path, json.dumps(obj, indent=2) + "\n")


def copy(src_rel, dst_rel):
    shutil.copy(os.path.join(CNE, src_rel), p(*dst_rel.split("/")))


# ---------------------------------------------------------------- characters
# The sheets face left; as an opponent they are mirrored to face right, so
# LEFT/RIGHT swap and x offsets flip. Shadow BF's sheet is also scaled.
SWAP = {"singLEFT": "singRIGHT", "singRIGHT": "singLEFT"}


def mirrored_bf(name, asset, icon_id, sx=1.0, sy=1.0, swing=False):
    anims = []
    for anim, prefix, x, y in shadowsprite.CNE_ANIMS:
        anims.append({"name": SWAP.get(anim, anim), "prefix": prefix, "offsets": [-round(x * sx), round(y * sy)],
                      "frameRate": 24, "looped": False})
    if swing:
        x, y = shadowsprite.POSE_OFFSET["BF idle dance"]
        anims.append({"name": "swing", "prefix": "BF swing", "offsets": [-round(x * sx), round(y * sy)],
                      "frameRate": 18, "looped": False})
    return {"version": "1.0.0", "name": name, "renderType": "sparrow", "assetPath": f"characters/{asset}",
            "flipX": True, "scale": 1.0, "singTime": 8.0, "startingAnimation": "idle",
            # the frames are padded below the feet for drips
            "offsets": [0, round(shadowsprite.PAD_BOTTOM * sy)], "cameraOffsets": [0, 0],
            "healthIcon": {"id": icon_id, "flipX": False},
            "animations": anims}


def shadow_bf():
    """Shadow BF is drawn from scratch on one fixed rig: no per-animation offsets.
    The game stands a character on the bottom-middle of its frame; his feet sit
    above the frame's bottom and a little off-centre once mirrored."""
    anims = [{"name": SWAP.get(a, a), "prefix": pre, "offsets": [0, 0], "frameRate": 24, "looped": False}
             for a, pre, _, _ in shadowsprite.CNE_ANIMS]
    anims.append({"name": "swing", "prefix": "BF swing", "offsets": [0, 0], "frameRate": 18, "looped": False})
    dx = shadowbf.W / 2 - shadowbf.FEET_MIRRORED_X
    dy = shadowbf.H - shadowbf.FEET_Y
    return {"version": "1.0.0", "name": "Shadow BF", "renderType": "sparrow", "assetPath": "characters/bf-shadow",
            "flipX": True, "scale": 1.0, "singTime": 8.0, "startingAnimation": "idle",
            "offsets": [round(dx), round(dy)], "cameraOffsets": [0, -40],
            "healthIcon": {"id": "sl-shadow", "flipX": False}, "animations": anims}


def build_characters():
    for f in ("tv.png", "tv.xml", "bf-shadow.png", "bf-shadow.xml", "bf-double.png", "bf-double.xml"):
        copy(f"images/characters/{f}", f"images/characters/{f}")
    copy("images/icons/tv.png", "images/icons/icon-sl-tv.png")
    copy("images/icons/bf-shadow.png", "images/icons/icon-sl-shadow.png")
    copy("images/icons/bf-double.png", "images/icons/icon-sl-double.png")
    write_json(p("data", "characters", "sl-tv.json"), {
        "version": "1.0.0", "name": "The TV", "renderType": "sparrow", "assetPath": "characters/tv",
        "flipX": False, "scale": 1.0, "singTime": 4.0, "startingAnimation": "idle",
        "offsets": [0, 0], "cameraOffsets": [60, 0], "healthIcon": {"id": "sl-tv"},
        "animations": [{"name": n, "prefix": pre, "offsets": [0, 0], "frameRate": 24, "looped": False}
                       for n, pre in (("idle", "idle"), ("singLEFT", "left"), ("singDOWN", "down"),
                                      ("singUP", "up"), ("singRIGHT", "right"))],
    })
    write_json(p("data", "characters", "sl-shadow.json"), shadow_bf())
    write_json(p("data", "characters", "sl-double.json"), mirrored_bf("Distorted BF", "bf-double", "sl-double"))


# ---------------------------------------------------------------- stages
# Codename world: dad at (100,100), boyfriend at (770,100); V-Slice places a
# character by the bottom-centre of its frame, so these are the feet points.
STAGES = {
    "sl-living-room": dict(name="Living Room", room="living-room", dad=[380, 875],
                           glows=[("tvglow", -364, -35), ("lampglow", 1320, -190)]),
    "sl-bedroom": dict(name="Bedroom", room="bedroom", dad=[305, 862],
                       glows=[("doorglow", -80, -140), ("moonbeam", 780, 250)]),
    "sl-hallway": dict(name="Hallway", room="hallway", dad=[305, 862],
                       glows=[("lamplight", -154, -106)]),
}


def build_stages():
    for sid, st in STAGES.items():
        room = st["room"]
        for f in os.listdir(os.path.join(CNE, "images", "stages", room)):
            copy(f"images/stages/{room}/{f}", f"images/stages/{room}/{f}")
        props = [{"name": "room", "assetPath": f"stages/{room}/room", "position": [-750, -350], "zIndex": 0,
                  "scroll": [1, 1], "scale": [1, 1], "isPixel": False, "danceEvery": 0, "animType": "sparrow",
                  "animations": []}]
        for i, (g, x, y) in enumerate(st["glows"]):
            props.append({"name": g, "assetPath": f"stages/{room}/{g}", "position": [x, y], "zIndex": 400 + i,
                          "scroll": [1, 1], "scale": [1, 1], "isPixel": False, "danceEvery": 0,
                          "animType": "sparrow", "animations": []})
        write_json(p("data", "stages", f"{sid}.json"), {
            "version": "1.0.2", "name": st["name"], "cameraZoom": 0.85, "props": props,
            "characters": {
                "bf": {"position": [975, 862], "zIndex": 300, "cameraOffsets": [-120, -110]},
                "dad": {"position": st["dad"], "zIndex": 200, "cameraOffsets": [150, -110]},
                "gf": {"position": [640, 800], "zIndex": 100, "cameraOffsets": [0, 0]},
            },
        })
        write(p("scripts", "stages", f"{sid}.hxc"), STAGE_HXC[sid])


# ---------------------------------------------------------------- songs
def chart_notes(s, info, diff, speed):
    c = music.build_chart(s, diff, speed, info["cne_opp"], info["cne_stage"])
    notes = []
    for line in c["strumLines"][:2]:
        add = 4 if line["type"] == 0 else 0         # Codename type 0 = opponent
        for n in line["notes"]:
            note = {"t": round(n["time"], 3), "d": n["id"] + add}
            if n.get("sLen", 0) > 0:
                note["l"] = round(n["sLen"], 3)
            notes.append(note)
    notes.sort(key=lambda n: (n["t"], n["d"]))
    events = []
    for e in c["events"]:
        if e["name"] == "Camera Movement":
            events.append({"t": round(e["time"], 3), "e": "FocusCamera", "v": 1 if e["params"][0] == 0 else 0})
    return notes, events


def build_song(make):
    s = make()
    info = SONG_INFO[s.folder]
    sid = s.folder
    notes, scroll, events = {}, {}, None
    for diff, speed in zip(DIFFS, info["speeds"]):
        n, ev = chart_notes(s, info, diff, speed)
        notes[diff] = n
        scroll[diff] = speed
        events = events or ev
    write_json(p("data", "songs", sid, f"{sid}-chart.json"), {
        "version": "2.0.0", "scrollSpeed": scroll, "events": events, "notes": notes,
        "generatedBy": "Sleepless build (vslice.py)",
    })
    write_json(p("data", "songs", sid, f"{sid}-metadata.json"), {
        "version": "2.2.4", "songName": s.title, "artist": "Sleepless", "charter": "Sleepless",
        "offsets": {},
        "playData": {
            "songVariations": [], "difficulties": list(DIFFS),
            "characters": {"player": "bf", "girlfriend": "", "opponent": info["opp"],
                           "playerVocals": ["bf"], "opponentVocals": [info["opp"]]},
            "stage": info["stage"], "noteStyle": "funkin",
            "ratings": dict(zip(DIFFS, info["ratings"])),
            "previewStart": int(s.tbar(s.sections[1]["start"]) * 1000) if len(s.sections) > 1 else 0,
            "previewEnd": int(s.tbar(s.sections[1]["start"]) * 1000 + 15000) if len(s.sections) > 1 else 15000,
        },
        "generatedBy": "Sleepless build (vslice.py)",
        "timeChanges": [{"t": 0, "b": 0, "bpm": float(s.bpm), "bt": [4, 4, 4, 4]}],
    })
    shutil.copy(os.path.join(CNE, "songs", sid, "song", "Inst.ogg"), p("songs", sid, "Inst.ogg"))
    print(f"singing {s.title} (two vocal tracks)...")
    music.save_ogg(s.render_voices("bf"), p("songs", sid, "Voices-bf.ogg"), 0.85)
    music.save_ogg(s.render_voices("opp"), p("songs", sid, f"Voices-{info['opp']}.ogg"), 0.85)
    write(p("scripts", "songs", f"{sid}.hxc"), song_hxc(s, info))
    return s.title, {d: sum(1 for n in notes[d] if n["d"] < 4) for d in DIFFS}


# ---------------------------------------------------------------- week
def build_level(titles):
    copy("images/menus/storymenu/weeks/sleepless.png", "images/storymenu/titles/sleepless.png")
    write_json(p("data", "levels", "sleepless.json"), {
        "version": "1.0.0", "name": "SLEEPLESS", "titleAsset": "storymenu/titles/sleepless",
        "props": [], "background": "#16121F", "visible": True,
        "songs": list(SONG_INFO),
    })
    for f in os.listdir(os.path.join(CNE, "shaders")):
        copy(f"shaders/{f}", f"shaders/{f}")
    copy("sounds/sl-thunk.ogg", "sounds/sl-thunk.ogg")
    from PIL import Image
    logo = Image.open(os.path.join(CNE, "images", "menus", "titlescreen", "logo.png")).convert("RGBA")
    first = logo.crop((0, 0, logo.width // 2, logo.height // 7))
    icon = Image.new("RGBA", (150, 150), (14, 12, 22, 255))
    first.thumbnail((140, 140))
    icon.alpha_composite(first, ((150 - first.width) // 2, (150 - first.height) // 2))
    icon.save(p("_polymod_icon.png"))
    write_json(p("_polymod_meta.json"), {
        "title": "Sleepless",
        "description": "You came home, watched a long movie and went to bed. Something in the house is "
                       "still awake. An analog-horror week: three songs, VHS shaders, scares.",
        "contributors": [{"name": "Sleepless"}],
        "api_version": API_VERSION, "mod_version": "1.0.0", "license": "CC-BY-NC-4.0",
    })


# ---------------------------------------------------------------- scripts (HScript, Polymod)
SONG_HXC = r"""// Sleepless: VHS look, camcorder overlay, story cards, beat bumps and scares.
// Generated by tools/sleepless/vslice.py.
import flixel.FlxCamera;
import flixel.FlxG;
import flixel.FlxSprite;
import flixel.addons.display.FlxRuntimeShader;
import flixel.text.FlxText;
import flixel.tweens.FlxTween;
import flixel.util.FlxTimer;
import funkin.Conductor;
import funkin.Paths;
import funkin.Preferences;
import funkin.audio.FunkinSound;
import funkin.play.PlayState;
import funkin.play.song.Song;
import openfl.filters.ShaderFilter;
import openfl.utils.Assets;

class __CLASS__ extends Song
{
__DATA__
  var owner:Dynamic = null;
  var vhs:FlxRuntimeShader = null;
  var glitch:FlxRuntimeShader = null;
  var charShader:FlxRuntimeShader = null;
  var gameFilters:Array<Dynamic> = null;
  var camOSD:FlxCamera = null;
  var osdTime:FlxText = null;
  var osdPlay:FlxText = null;
  var caption:FlxText = null;
  var bigText:FlxText = null;
  var black:FlxSprite = null;
  var dark:FlxSprite = null;
  var cardTexts:Array<FlxText> = [];
  var endTexts:Array<FlxText> = [];
  var glitchAmt:Float = 0;
  var chromaKick:Float = 0;
  var dadFlash:Float = 0;
  var darkTarget:Float = 0;
  var section:Int = -1;
  var dadBaseX:Float = 0;
  var drain:Float = 0;
  var koReveal:Bool = false;
  var koTexts:Array<FlxText> = [];

  function new()
  {
    super('__ID__');
  }

  function makeText(y:Float, size:Int, s:String, centered:Bool, x:Float):FlxText
  {
    var t = new FlxText(centered ? 0 : x, y, centered ? FlxG.width : 0, s, size);
    t.setFormat(Paths.font("vcr.ttf"), size, 0xFFFFFFFF, centered ? "center" : "left");
    t.cameras = [camOSD];
    PlayState.instance.add(t);
    return t;
  }

  function sectionAt(beat:Float):Int
  {
    for (i in 0...secStart.length) if (beat >= secStart[i] && beat < secEnd[i]) return i;
    return secStart.length - 1;
  }

  function dad():Dynamic
  {
    return PlayState.instance.currentStage == null ? null : PlayState.instance.currentStage.getDad();
  }

  function bf():Dynamic
  {
    return PlayState.instance.currentStage == null ? null : PlayState.instance.currentStage.getBoyfriend();
  }

  function setup():Void
  {
    var ps = PlayState.instance;
    if (owner != ps)
    {
      owner = ps;
      cardTexts = [];
      endTexts = [];
      koTexts = [];
      vhs = new FlxRuntimeShader(Assets.getText(Paths.frag("sl-vhs")));
      glitch = new FlxRuntimeShader(Assets.getText(Paths.frag("sl-glitch")));
      vhs.setFloat("iTime", 0); vhs.setFloat("amount", 0.6);
      glitch.setFloat("iTime", 0); glitch.setFloat("amount", 0);
      gameFilters = [new ShaderFilter(vhs), new ShaderFilter(glitch)];
      ps.camGame.filters = gameFilters;
      if (MODE == "shadow") charShader = new FlxRuntimeShader(Assets.getText(Paths.frag("sl-silhouette")));
      else if (MODE == "doppel") charShader = new FlxRuntimeShader(Assets.getText(Paths.frag("sl-doppel")));
      else charShader = null;
      if (charShader != null && dad() != null)
      {
        charShader.setFloat("iTime", 0); charShader.setFloat("glitch", 0);
        dad().shader = charShader;
      }

      dark = new FlxSprite().makeGraphic(FlxG.width * 4, FlxG.height * 4, 0xFF000000);
      dark.scrollFactor.set(0, 0);
      dark.screenCenter();
      dark.alpha = 0;
      ps.add(dark);

      camOSD = new FlxCamera();
      camOSD.bgColor = 0x00000000;
      FlxG.cameras.add(camOSD, false);

      osdPlay = makeText(34, 34, "PLAY >", false, 48);
      makeText(34, 34, "SP", false, FlxG.width - 120);
      makeText(FlxG.height - 74, 28, DATE, false, 48);
      osdTime = makeText(FlxG.height - 74, 28, "", false, FlxG.width - 330);
      caption = makeText(FlxG.height - 170, 26, "", true, 0);
      caption.color = 0xFFDDDDDD;

      black = new FlxSprite().makeGraphic(FlxG.width, FlxG.height, 0xFF000000);
      black.cameras = [camOSD];
      ps.add(black);

      bigText = makeText(FlxG.height / 2 - 40, 64, "", true, 0);
      bigText.color = 0xFFFF2020;

      for (i in 0...CARD.length)
      {
        var t = makeText(FlxG.height / 2 - 90 + i * 60, i == 0 ? 52 : 34, CARD[i], true, 0);
        cardTexts.push(t);
      }
      if (dad() != null) dadBaseX = dad().x;
    }

    // (re)start state: also runs again when the song is retried
    for (t in endTexts) t.visible = false;
    for (t in koTexts) t.visible = false;
    koReveal = false;
    section = -1;
    glitchAmt = 0; chromaKick = 0; dadFlash = 0; darkTarget = 0;
    dark.alpha = 0;
    caption.alpha = 0;
    bigText.visible = false;
    ps.camGame.filters = gameFilters;
    if (dad() != null)
    {
      dad().color = 0xFFFFFFFF;
      dad().x = dadBaseX;
      if (MODE == "shadow") dad().alpha = 0;
    }
    black.alpha = CARD.length > 0 ? 1 : 0;
    for (i in 0...cardTexts.length)
    {
      var t = cardTexts[i];
      FlxTween.cancelTweensOf(t);
      t.alpha = 0;
      FlxTween.tween(t, {alpha: 1}, 0.8, {startDelay: 0.3 + i * 1.1});
    }
    var d = PlayState.instance.currentDifficulty;
    drain = MODE != "doppel" ? 0 : (d == "hard" ? 0.016 : (d == "normal" ? 0.01 : 0));
  }

  public override function onCountdownStart(event:CountdownScriptEvent):Void
  {
    super.onCountdownStart(event);
    setup();
  }

  public override function onGameOver(event:ScriptEvent):Void
  {
    super.onGameOver(event);
    if (PlayState.instance != null) PlayState.instance.camGame.filters = [];
  }

  function fmtTime(s:Float):String
  {
    var t = Std.int(s) % 86400;
    var h = Std.int(t / 3600);
    var m = Std.int((t % 3600) / 60);
    var sec = t % 60;
    var ap = h >= 12 ? "PM" : "AM";
    var h12 = h % 12;
    if (h12 == 0) h12 = 12;
    return h12 + ":" + (m < 10 ? "0" : "") + m + ":" + (sec < 10 ? "0" : "") + sec + " " + ap;
  }

  function bump(g:Float, h:Float):Void
  {
    if (!Preferences.zoomCamera) return;
    PlayState.instance.cameraBopMultiplier += g;
    PlayState.instance.camHUD.zoom += h;
  }

  function showCaption(s:String):Void
  {
    caption.text = s;
    caption.alpha = 1;
    FlxTween.cancelTweensOf(caption);
    FlxTween.tween(caption, {alpha: 0}, 1.2, {startDelay: 1.8});
  }

  function scare(s:String):Void
  {
    showCaption(s);
    PlayState.instance.camGame.shake(0.004, 0.35);
    glitchAmt = Math.max(glitchAmt, 0.35);
    var b = bf();
    if (b == null || !b.hasAnimation("scared")) return;
    var a:String = b.getCurrentAnimation();
    if (a == null || a.indexOf("sing") != 0)
    {
      b.playAnimation("scared", true, true);
      new FlxTimer().start(1.3, function(tmr) { if (bf() != null) bf().dance(true); });
    }
  }

  function flashWord(s:String):Void
  {
    bigText.text = s;
    bigText.visible = true;
    glitchAmt = 1;
    new FlxTimer().start(0.09, function(tmr) { bigText.visible = false; });
    new FlxTimer().start(0.18, function(tmr) { bigText.visible = true; });
    new FlxTimer().start(0.26, function(tmr) { bigText.visible = false; });
  }

  // The knockout at the end of Can't Sleep: he steps into the light, swings, THUNK.
  function knockout():Void
  {
    var ps = PlayState.instance;
    FunkinSound.playOnce(Paths.sound("sl-thunk"), 1.0);
    if (Preferences.flashingLights) ps.camGame.flash(0xFFFFFFFF, 0.3);
    ps.camGame.shake(0.03, 0.45);
    ps.camHUD.shake(0.02, 0.45);
    glitchAmt = 1;
    black.alpha = 1;
    showCaption("[THUNK]");
    if (koTexts.length == 0)
      for (j in 0...KO_CARD.length)
        koTexts.push(makeText(FlxG.height / 2 - 90 + j * 60, j == 0 ? 52 : 34, KO_CARD[j], true, 0));
    for (j in 0...koTexts.length)
    {
      var t = koTexts[j];
      t.visible = true;
      t.alpha = 0;
      FlxTween.tween(t, {alpha: 1}, 0.8, {startDelay: 1.2 + j * 1.0});
    }
  }

  function enterSection(i:Int):Void
  {
    darkTarget = secDark[i] == 2 ? 0.78 : (secDark[i] == 1 ? 0.3 : 0);
    if (secImpact[i])
    {
      if (Preferences.flashingLights) PlayState.instance.camGame.flash(MODE == "tv" ? 0xFFFFFFFF : 0xFFFF2020, 0.6);
      PlayState.instance.camGame.shake(0.008, 0.4);
      glitchAmt = 1;
      if (MODE == "tv" && dad() != null) dad().color = 0xFFFF9C9C;   // the friendly TV turns
    }
  }

  public override function onBeatHit(event:SongTimeScriptEvent):Void
  {
    super.onBeatHit(event);
    if (owner != PlayState.instance) return;
    var curBeat:Int = event.beat;
    if (curBeat < 0) return;
    var i = sectionAt(curBeat);
    if (i != section)
    {
      section = i;
      enterSection(i);
    }
    var into = curBeat - secStart[i];
    var len = secEnd[i] - secStart[i];
    if (secInt[i] == 1 && curBeat % 2 == 0) bump(0.012, 0.025);
    else if (secInt[i] == 2) bump(0.01 + 0.02 * into / len, 0.02 + 0.035 * into / len);
    else if (secInt[i] >= 3)
    {
      if (curBeat % 4 == 0) bump(0.045, 0.07); else bump(0.022, 0.035);
      chromaKick = 1;
    }
    if (secGlitch[i] && FlxG.random.bool(secInt[i] >= 3 ? 30 : 12)) glitchAmt = Math.max(glitchAmt, FlxG.random.float(0.3, 0.8));

    for (k in 0...SFX_BEAT.length) if (SFX_BEAT[k] == curBeat) scare(SFX_TEXT[k]);
    for (k in 0...SUB_BEAT.length) if (SUB_BEAT[k] == curBeat) flashWord(SUB_TEXT[k]);

    if (curBeat == CARD_OUT && cardTexts.length > 0)
    {
      FlxTween.tween(black, {alpha: 0}, 1.4);
      for (t in cardTexts) FlxTween.tween(t, {alpha: 0}, 1.0);
    }
    if (END_BEAT >= 0 && curBeat == END_BEAT)
    {
      FlxTween.tween(black, {alpha: 1}, 2.0);
      if (endTexts.length == 0)
        for (j in 0...END_CARD.length)
          endTexts.push(makeText(FlxG.height / 2 - 90 + j * 60, j == 0 ? 52 : 34, END_CARD[j], true, 0));
      for (j in 0...endTexts.length)
      {
        var t = endTexts[j];
        t.visible = true;
        t.alpha = 0;
        FlxTween.tween(t, {alpha: 1}, 0.8, {startDelay: 2.0 + j * 1.0});
      }
    }
    if (KO_BEAT >= 0)
    {
      if (curBeat == KO_BEAT - 3) koReveal = true;
      if (curBeat == KO_BEAT - 1 && dad() != null && dad().hasAnimation("swing")) dad().playAnimation("swing", true, true);
      if (curBeat == KO_BEAT) knockout();
    }
    if (MODE == "tv" && curBeat == TV_OFF_BEAT)
    {
      if (dad() != null) dad().color = 0xFF1A1A1A;
      glitchAmt = 1;
      showCaption("[the TV clicks off]");
    }
  }

  public override function onStepHit(event:SongTimeScriptEvent):Void
  {
    super.onStepHit(event);
    if (owner != PlayState.instance || section < 0) return;
    var i = section;
    var curStep:Int = event.step;
    // builds: bumps on the off-beat 8ths in the last bar
    if (secInt[i] == 2 && curStep >= secEnd[i] * 4 - 16 && curStep % 2 == 0 && curStep % 4 != 0) bump(0.015, 0.03);
  }

  public override function onNoteHit(event:HitNoteScriptEvent):Void
  {
    super.onNoteHit(event);
    if (owner != PlayState.instance || event.note == null) return;
    if (event.note.noteData.getMustHitNote()) return;          // only the opponent's notes
    dadFlash = 1;
    chromaKick = Math.max(chromaKick, 0.4);
    if (drain > 0 && PlayState.instance.health > 0.3) PlayState.instance.health -= drain;
  }

  public override function onUpdate(event:UpdateScriptEvent):Void
  {
    super.onUpdate(event);
    var ps = PlayState.instance;
    if (ps == null || owner != ps || vhs == null) return;
    var elapsed:Float = event.elapsed;
    var t:Float = Conductor.instance.songPosition / 1000;
    vhs.setFloat("iTime", t);
    vhs.setFloat("amount", 0.55 + chromaKick * 0.7 + glitchAmt * 0.5);
    glitch.setFloat("iTime", t);
    glitch.setFloat("amount", glitchAmt);
    if (charShader != null)
    {
      charShader.setFloat("iTime", t);
      charShader.setFloat("glitch", Math.min(1, glitchAmt + dadFlash * 0.4));
    }
    glitchAmt = Math.max(0, glitchAmt - elapsed * 4);
    chromaKick = Math.max(0, chromaKick - elapsed * 5);
    dadFlash = Math.max(0, dadFlash - elapsed * 2.5);

    var dt = darkTarget;
    if (dt > 0.5 && FlxG.random.bool(3)) dt -= 0.35;      // the lights stutter
    dark.alpha += (dt - dark.alpha) * Math.min(1, elapsed * 4);

    osdTime.text = fmtTime(CLOCK + Math.max(0, t) * 6);
    osdPlay.text = (Std.int(t * 2) % 2 == 0) ? "PLAY >" : "PLAY";

    if (section >= 0 && dad() != null)
    {
      if (MODE == "shadow")
      {
        var base = secDark[section] == 2 ? 0.12 : (secInt[section] >= 3 ? 0.85 : (secInt[section] >= 1 ? 0.3 : 0.08));
        dad().alpha = koReveal ? 1 : Math.min(1, base + dadFlash * 0.6);
      }
      if (MODE == "doppel")
      {
        var j = secInt[section] >= 3 ? 7 : (secGlitch[section] ? 3 : 1);
        dad().x = dadBaseX + FlxG.random.float(-j, j);
      }
      if (secFinale[section]) ps.camHUD.angle = Math.sin(t * Math.PI * BPM / 120) * 2.5;
      else ps.camHUD.angle += (0 - ps.camHUD.angle) * Math.min(1, elapsed * 5);
    }
  }
}
"""

STAGE_HXC = {
    "sl-living-room": """// Living room: the TV light breathes and jumps when it sings, and dies when it clicks off.
import flixel.FlxG;
import funkin.Conductor;
import funkin.play.stage.Stage;

class SleeplessLivingRoom extends Stage
{
  var flick:Float = 0;
  var tvOffBeat:Int = __TVOFF__;
  var tvOff:Bool = false;

  function new() { super('sl-living-room'); }

  public override function onCountdownStart(event:CountdownScriptEvent):Void
  {
    super.onCountdownStart(event);
    tvOff = false;
    flick = 0;
  }

  public override function onNoteHit(event:HitNoteScriptEvent):Void
  {
    super.onNoteHit(event);
    if (event.note != null && !event.note.noteData.getMustHitNote()) flick = 1;
  }

  public override function onBeatHit(event:SongTimeScriptEvent):Void
  {
    super.onBeatHit(event);
    if (tvOffBeat >= 0 && event.beat >= tvOffBeat) tvOff = true;
  }

  public override function onUpdate(event:UpdateScriptEvent):Void
  {
    super.onUpdate(event);
    var tv = getNamedProp('tvglow');
    var lamp = getNamedProp('lampglow');
    if (tv == null || lamp == null) return;
    flick = Math.max(0, flick - event.elapsed * 3);
    tv.alpha = tvOff ? 0 : 0.55 + 0.15 * Math.sin(Conductor.instance.songPosition / 90) + FlxG.random.float(0, 0.1) + flick * 0.35;
    lamp.alpha = FlxG.random.bool(1) ? 0.3 : 0.75;
  }
}
""",
    "sl-bedroom": """// Bedroom: moonlight drifts, the doorway pulses when something sings from it.
import funkin.Conductor;
import funkin.play.stage.Stage;

class SleeplessBedroom extends Stage
{
  var pulse:Float = 0;

  function new() { super('sl-bedroom'); }

  public override function onNoteHit(event:HitNoteScriptEvent):Void
  {
    super.onNoteHit(event);
    if (event.note != null && !event.note.noteData.getMustHitNote()) pulse = 1;
  }

  public override function onUpdate(event:UpdateScriptEvent):Void
  {
    super.onUpdate(event);
    var moon = getNamedProp('moonbeam');
    var door = getNamedProp('doorglow');
    if (moon == null || door == null) return;
    pulse = Math.max(0, pulse - event.elapsed * 2);
    moon.alpha = 0.6 + 0.2 * Math.sin(Conductor.instance.songPosition / 1500);
    door.alpha = 0.15 + pulse * 0.6;
  }
}
""",
    "sl-hallway": """// Hallway: the ceiling light is dying.
import flixel.FlxG;
import funkin.play.stage.Stage;

class SleeplessHallway extends Stage
{
  var off:Float = 0;

  function new() { super('sl-hallway'); }

  public override function onBeatHit(event:SongTimeScriptEvent):Void
  {
    super.onBeatHit(event);
    if (FlxG.random.bool(12)) off = FlxG.random.float(0.05, 0.25);
  }

  public override function onUpdate(event:UpdateScriptEvent):Void
  {
    super.onUpdate(event);
    var lamp = getNamedProp('lamplight');
    if (lamp == null) return;
    off -= event.elapsed;
    lamp.alpha = (off > 0 || FlxG.random.bool(2)) ? 0.1 : 0.85;
  }
}
""",
}


def song_hxc(s, info):
    """Reuse the Codename script's song data block, re-typed as class fields."""
    cne = scripts.song_script(s, info["mode"], info["clock"], "OCT 31 1998")
    block = cne[cne.index("var MODE"):cne.index("// ---------------------------------------------------------------- state")]
    fields = []
    for line in block.strip().splitlines():
        name, value = line[4:].rstrip(";").split(" = ", 1)
        if value.startswith('"'):
            typ = "String"
        elif value.startswith("["):
            inner = value[1:-1].strip()
            if not inner:
                # empty arrays: type them from the name
                typ = "Array<String>" if name.endswith("TEXT") or name in ("CARD", "END_CARD", "KO_CARD") else "Array<Int>"
            elif inner.startswith('"'):
                typ = "Array<String>"
            elif inner.split(",")[0].strip() in ("true", "false"):
                typ = "Array<Bool>"
            else:
                typ = "Array<Int>"
        else:
            typ = "Int"
        fields.append(f"  var {name}:{typ} = {value};")
    cls = "Sleepless" + "".join(w.capitalize() for w in s.folder.split("-")) + "Song"
    return SONG_HXC.replace("__CLASS__", cls).replace("__ID__", s.folder).replace("__DATA__", "\n".join(fields))


README = """SLEEPLESS for the official Friday Night Funkin' (FNF Mobile on Android / iOS, or the PC game)

INSTALL (no unzipping needed)
  1. Open the game once, then close it, so its "mods" folder exists.
  2. Put Sleepless-Mobile.zip itself, still zipped, into the game's "mods" folder:
       Android: Android/data/me.funkin.fnf/files/mods/
                Tip: the game's Options menu has OPEN DATA FOLDER, which opens the
                folder that has "mods" in it.
       iPhone/iPad: Files app > On My iPhone > Friday Night Funkin' > mods
       PC: the "mods" folder next to the game.
  3. Start the game. The SLEEPLESS week is in Story Mode, and its songs are in Freeplay.

  If you'd rather unzip it: unzip it into its own folder inside "mods", so you get
  mods/Sleepless-Mobile/_polymod_meta.json. The file must not end up a folder deeper
  (mods/Sleepless-Mobile/Sleepless-Mobile/...). Delete any older Sleepless copy first.

NEEDS a game version that loads API 0.8.x mods (keep the app updated).

WHAT'S DIFFERENT FROM THE PC (CODENAME ENGINE) VERSION
  - Same songs, charts, characters, rooms, VHS shaders, story cards, captions and scares.
  - The menus stay the game's own: the official game doesn't let a mod restyle them
    safely, so only the week and the songs are added.
"""


def main():
    if not os.path.isdir(CNE):
        sys.exit("Build the Codename version first: python3 fnf-mods/tools/sleepless/build.py")
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(MOD)
    build_characters()
    with Pool(3) as pool:
        results = pool.map(build_song, songs.SONGS)
    # the living room needs the beat the TV clicks off, from the song data
    lf = songs.SONGS[0]()
    tvoff = next((s for s in lf.sections if s.get("tv_off")), None)
    STAGE_HXC["sl-living-room"] = STAGE_HXC["sl-living-room"].replace(
        "__TVOFF__", str(tvoff["start"] * 4 + 4 + 2 if tvoff else -1))
    build_stages()
    build_level([r[0] for r in results])
    write(os.path.join(MOD, "README.txt"), README)
    out = os.path.join(ROOT, "Sleepless-Mobile.zip")
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _, files in os.walk(OUT):
            for fn in sorted(files):
                full = os.path.join(base, fn)
                # the mod's files at the zip's root: the game loads the zip as-is
                z.write(full, os.path.relpath(full, MOD))
    for title, counts in results:
        print(f"  {title:14s} player notes {counts}")
    print(f"zip: {out} ({os.path.getsize(out) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
