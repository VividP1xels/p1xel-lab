// Pixel Lab stage: the sign blinks with the beat and the sky drifts.
var skyStartX:Float = 0;

function postCreate() {
	skyStartX = sky.x;
}

function beatHit(curBeat:Int) {
	sign.alpha = 1;
	sign.color = (curBeat % 2 == 0) ? 0xFFFFFFFF : 0xFFFF9AD5;
}

function update(elapsed:Float) {
	if (sign.alpha > 0.55) sign.alpha -= elapsed * 1.5;
	sky.x = skyStartX + Math.sin(Conductor.songPosition / 4000) * 25;
}
