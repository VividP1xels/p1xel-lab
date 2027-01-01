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

var post = null;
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
		camGame.addShader(post);
	}
	redRoom = stage.getSprite("room-red");
	redRoom.alpha = 0;
	dark = new FlxSprite().makeGraphic(FlxG.width * 4, FlxG.height * 4, 0xFF000000);
	dark.scrollFactor.set(0, 0);
	dark.screenCenter();
	dark.alpha = 0;
	insert(members.indexOf(dad), dark);

	camScare = new FlxCamera();
	camScare.bgColor = 0x00000000;
	FlxG.cameras.add(camScare, false);
	face = new FlxSprite().loadGraphic(Paths.image("scare"));
	face.cameras = [camScare];
	face.screenCenter();
	face.visible = false;
	add(face);
}

function bump(g:Float, h:Float) {
	camGame.zoom += g;
	camHUD.zoom += h;
}

function setRed(on:Bool) {
	red = on;
	redRoom.alpha = on ? 1 : 0;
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
		setRed(true);
	}
	if (curBeat >= DROP1 && curBeat < QUIET) {
		bump(curBeat % 4 == 0 ? 0.035 : 0.015, curBeat % 4 == 0 ? 0.04 : 0.02);
		pulse = curBeat % 4 == 0 ? 0.8 : 0.45;
	}
	if (curBeat == QUIET) {
		setRed(false);
		tape = 1;
		FlxTween.tween(dark, {alpha: 0.82}, 2);
	}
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
		setRed(true);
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
	mood += ((red ? 1 : 0) - mood) * Math.min(1, elapsed * 8);
	if (post != null) {
		post.iTime = Math.max(0, Conductor.songPosition / 1000);
		post.amount = Options.flashingMenu ? amt : 0;
		post.pulse = pulse;
		post.mood = mood;
		post.tape = tape;
	}
}
