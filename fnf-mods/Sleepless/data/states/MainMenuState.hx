// Sleepless: the menus are a tape playing back.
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
		vhs.amount = 0.35;
		FlxG.camera.addShader(vhs);
	}
	osdCam = new FlxCamera();
	osdCam.bgColor = 0;
	FlxG.cameras.add(osdCam, false);
	osdPlay = txt(40, 24, 30, "PLAY >");
	osdTime = txt(FlxG.width - 260, FlxG.height - 52, 26, "SP 0:00:00");
	txt(FlxG.width - 260, 24, 26, "MENU");
	try { magenta.color = 0xFF8A1420; } catch (e:Dynamic) {}
}

function update(elapsed) {
	t += elapsed;
	if (vhs != null) vhs.iTime = t;
	osdPlay.text = (Std.int(t * 2) % 2 == 0) ? "PLAY >" : "PLAY";
	var s = Std.int(t);
	osdTime.text = "SP " + Std.int(s / 3600) + ":" + StringTools.lpad(Std.string(Std.int(s / 60) % 60), "0", 2) + ":" + StringTools.lpad(Std.string(s % 60), "0", 2);
}
