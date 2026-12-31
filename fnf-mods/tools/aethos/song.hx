// Song one: Jerald starts out smug, grins, goes quiet, then stops pretending.
import flixel.FlxCamera;
import flixel.FlxSprite;
import flixel.tweens.FlxTween;
import funkin.backend.shaders.CustomShader;
import funkin.options.Options;

var GRIN = __GRIN__;
var QUIET = __QUIET__;
var SCARE = __SCARE__;
var DROP = __DROP__;
var OUTRO = __OUTRO__;

var glitch = null;
var amt:Float = 0;
var dark:FlxSprite;
var face:FlxSprite;
var camScare:FlxCamera;

function postCreate() {
	if (Options.gameplayShaders) {
		glitch = new CustomShader("aethos-glitch");
		glitch.iTime = 0;
		glitch.amount = 0;
		camGame.addShader(glitch);
	}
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

function setLook(suffix:String) {
	dad.idleSuffix = suffix;
	dad.dance();
}

function bump(g:Float, h:Float) {
	camGame.zoom += g;
	camHUD.zoom += h;
}

function beatHit(curBeat:Int) {
	if (curBeat == GRIN) setLook("-grin");
	if (curBeat == QUIET) {
		setLook("");
		FlxTween.tween(dark, {alpha: 0.82}, 2);
	}
	if (curBeat == SCARE) {
		face.visible = true;
		camScare.shake(0.012, 1.2);
		FlxTween.tween(face.scale, {x: 1.35, y: 1.35}, 1.5);
	}
	if (curBeat == DROP) {
		face.visible = false;
		setLook("-bruised");
		FlxTween.cancelTweensOf(dark);
		dark.alpha = 0;
		camGame.shake(0.01, 0.5);
		amt = 1;
	}
	if (curBeat == OUTRO) {
		dark.alpha = 0;
		FlxTween.tween(dark, {alpha: 0.95}, 3);
	}

	if (curBeat >= GRIN && curBeat < QUIET && curBeat % 2 == 0) bump(0.015, 0.02);
	if (curBeat >= DROP && curBeat < OUTRO) {
		bump(curBeat % 4 == 0 ? 0.045 : 0.02, curBeat % 4 == 0 ? 0.05 : 0.025);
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
	if (glitch != null) {
		glitch.iTime = Conductor.songPosition / 1000;
		glitch.amount = amt;
	}
}
