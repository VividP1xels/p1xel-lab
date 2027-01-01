// Song one: lamp light, then red, then quiet, then everything at once.
import flixel.FlxCamera;
import flixel.FlxSprite;
import flixel.tweens.FlxTween;
import funkin.backend.shaders.CustomShader;
import funkin.options.Options;

var DROP1 = __DROPONE__;
var GRIN = __GRIN__;
var QUIET = __QUIET__;
var SCARE = __SCARE__;
var DROP = __DROP__;
var OUTRO = __OUTRO__;
var SLAM = __SLAM__;
var LAST = __LAST__;

var post = null;
var roomShade = null;
var dadShade = null;
var bfShade = null;
var fear:Float = 0;
var fearTo:Float = 0;
var shock:Float = 0;
var room:FlxSprite;
var amt:Float = 0;
var pulse:Float = 0;
var tape:Float = 0.55;
var mood:Float = 0;
var red = false;
var redRoom:FlxSprite;
var dark:FlxSprite;
var face:FlxSprite;
var camScare:FlxCamera;

function postCreate() {
	if (Options.gameplayShaders) {
		post = new CustomShader("aethos-post");
		post.iTime = 0;
		post.amount = 0;
		post.pulse = 0;
		post.mood = 0;
		post.tape = tape;
		post.fear = 0;
		post.shock = 0;
		camGame.addShader(post);
	}
	room = stage.getSprite("room");
	redRoom = stage.getSprite("room-red");
	redRoom.visible = false;
	if (Options.gameplayShaders) {
		roomShade = new CustomShader("aethos-room");
		roomShade.iTime = 0;
		roomShade.mood = 0;
		roomShade.pulse = 0;
		roomShade.flick = 0;
		room.shader = redRoom.shader = roomShade;
		dadShade = lightUp(dad, -1, 0);
		bfShade = lightUp(boyfriend, 1, 1);
	}
	dark = new FlxSprite().makeGraphic(FlxG.width * 4, FlxG.height * 4, 0xFF000000);
	dark.scrollFactor.set(0, 0);
	dark.screenCenter();
	dark.alpha = 0;
	insert(members.indexOf(dad), dark);

	camScare = new FlxCamera();
	camScare.bgColor = 0x00000000;
	FlxG.cameras.add(camScare, false);
	face = new FlxSprite().loadGraphic(Paths.image("aethos-scare"));
	face.cameras = [camScare];
	face.screenCenter();
	face.visible = false;
	add(face);
}

// side: where the light comes from, -1 left or 1 right. warm: 0 window, 1 lamp
function lightUp(who, side:Float, warm:Float) {
	var s = new CustomShader("aethos-puppet");
	s.side = who.flipX ? -side : side;
	s.warm = warm;
	s.mood = 0;
	s.pulse = 0;
	who.shader = s;
	return s;
}

function bump(g:Float, h:Float) {
	camGame.zoom += g;
	camHUD.zoom += h;
}

function setRed(on:Bool) {
	red = on;
	redRoom.visible = on;
	room.visible = !on;
	dad.color = boyfriend.color = on ? 0xFFFFD8D0 : 0xFFFFFFFF;
}

function beatHit(curBeat:Int) {
	if (curBeat < GRIN && curBeat % 16 == 14) {
		// the lamp stutters
		dark.alpha = 0.55;
		FlxTween.tween(dark, {alpha: 0}, 0.35);
	}
	if (curBeat == DROP1) {
		camGame.shake(0.008, 0.4);
		amt = 0.7;
		shock = 1;
		setRed(true);
	}
	if (curBeat >= DROP1 && curBeat < QUIET) {
		bump(curBeat % 4 == 0 ? 0.035 : 0.015, curBeat % 4 == 0 ? 0.04 : 0.02);
		pulse = curBeat % 4 == 0 ? 0.8 : 0.45;
	}
	if (curBeat == QUIET) {
		setRed(false);
		tape = 1;
		fearTo = 1;
		FlxTween.tween(dark, {alpha: 0.72}, 2);
	}
	if (curBeat >= QUIET && curBeat < SCARE && curBeat % 4 == 0) pulse = 0.7;
	if (curBeat == SCARE) {
		face.visible = true;
		camScare.shake(0.012, 1.2);
		FlxTween.tween(face.scale, {x: 1.35, y: 1.35}, 1.5);
	}
	if (curBeat == DROP) {
		face.visible = false;
		FlxTween.cancelTweensOf(dark);
		dark.alpha = 0;
		camGame.shake(0.01, 0.5);
		amt = 1;
		tape = 0.7;
		fear = 0;
		fearTo = 0;
		shock = 1;
		setRed(true);
	}
	if (curBeat == SLAM || curBeat == LAST) {
		shock = 1;
		camGame.shake(0.008, 0.4);
	}
	if (curBeat == OUTRO) {
		dark.alpha = 0;
		FlxTween.tween(dark, {alpha: 0.95}, 3);
	}

	if (curBeat >= GRIN && curBeat < DROP1 && curBeat % 2 == 0) bump(0.015, 0.02);
	if (curBeat >= DROP && curBeat < OUTRO) {
		bump(curBeat % 4 == 0 ? 0.045 : 0.02, curBeat % 4 == 0 ? 0.05 : 0.025);
		pulse = curBeat % 4 == 0 ? 1 : 0.6;
		if (FlxG.random.bool(18)) amt = Math.max(amt, FlxG.random.float(0.2, 0.5));
	}
}

function onSongStart() {
	camZooming = true;
}

function onDadHit(event) {
	if (curBeat >= DROP) amt = Math.max(amt, 0.12);
}

function update(elapsed:Float) {
	amt = Math.max(0, amt - elapsed * 3);
	pulse = Math.max(0, pulse - elapsed * 4);
	shock = Math.max(0, shock - elapsed * 1.3);
	fear += (fearTo - fear) * Math.min(1, elapsed * 1.2);
	mood += ((red ? 1 : 0) - mood) * Math.min(1, elapsed * 8);
	if (post != null) {
		post.iTime = Math.max(0, Conductor.songPosition / 1000);
		post.amount = Options.flashingMenu ? amt : 0;
		post.pulse = pulse;
		post.mood = mood;
		post.tape = tape;
		post.fear = fear;
		post.shock = shock;
		roomShade.iTime = post.iTime;
		roomShade.mood = red ? 1 : 0;
		roomShade.pulse = pulse;
		roomShade.flick = Options.flashingMenu ? 1 : 0;
		dadShade.mood = bfShade.mood = mood;
		dadShade.pulse = bfShade.pulse = pulse;
	}
}
