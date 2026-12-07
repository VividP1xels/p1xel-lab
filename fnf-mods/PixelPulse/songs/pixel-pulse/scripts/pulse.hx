// Pixel Pulse: camera bumps and a flash when the duet finale hits.
var finaleBeat:Int = 144;
var endBeat:Int = 160;

function beatHit(curBeat:Int) {
	if (curBeat == finaleBeat) {
		camGame.flash(0xFFFFFFFF, 0.5);
		defaultCamZoom += 0.08;
	}
	if (curBeat >= finaleBeat && curBeat < endBeat) {
		camGame.zoom += 0.02;
		camHUD.zoom += 0.03;
	}
	if (curBeat == endBeat) defaultCamZoom -= 0.08;
}
