// Living room: the TV light breathes and jumps when it sings.
var flick:Float = 0;
var tvOffBeat:Int = 198;
var tvOff:Bool = false;
function onDadHit(event) { flick = 1; }
function beatHit(curBeat:Int) { if (tvOffBeat >= 0 && curBeat >= tvOffBeat) tvOff = true; }
function update(elapsed:Float) {
	flick = Math.max(0, flick - elapsed * 3);
	tvglow.alpha = tvOff ? 0 : 0.55 + 0.15 * Math.sin(Conductor.songPosition / 90) + FlxG.random.float(0, 0.1) + flick * 0.35;
	lampglow.alpha = FlxG.random.bool(1) ? 0.3 : 0.75;
}
