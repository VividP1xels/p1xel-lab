// Bedroom: moonlight drifts, the doorway pulses when something sings from it.
var pulse:Float = 0;
function onDadHit(event) { pulse = 1; }
function update(elapsed:Float) {
	pulse = Math.max(0, pulse - elapsed * 2);
	moonbeam.alpha = 0.6 + 0.2 * Math.sin(Conductor.songPosition / 1500);
	doorglow.alpha = 0.15 + pulse * 0.6;
}
