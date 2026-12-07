// Hallway: the ceiling light is dying.
var off:Float = 0;
function beatHit(curBeat:Int) {
	if (FlxG.random.bool(12)) off = FlxG.random.float(0.05, 0.25);
}
function update(elapsed:Float) {
	off -= elapsed;
	lamplight.alpha = (off > 0 || FlxG.random.bool(2)) ? 0.1 : 0.85;
}
