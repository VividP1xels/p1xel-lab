#pragma header
// Brings the background's three layers to life with only what is already drawn: living TV static,
// the torn house burning, the crystal floating, the vines swaying, light on the edges.
uniform float iTime;
uniform float part;  // 0 = sky, 1 = houses, 2 = piano and ruins
uniform float mood;  // 0 = pink, 1 = red
uniform float pulse; // beat hit, 0..1
uniform float flick; // 0 = calm, for players who turned flashing off

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

void main() {
	vec2 uv = openfl_TextureCoordv;
	float t = mod(iTime, 600.0);
	vec2 at = uv;
	if (part > 1.5) {
		// the crystal floats; its holder bends along and stays planted on the piano
		float hold = smoothstep(0.400, 0.440, uv.x) * (1.0 - smoothstep(0.545, 0.580, uv.x)) * (1.0 - smoothstep(0.440, 0.548, uv.y));
		at += hold * vec2(0.0022 * sin(t * 0.9 + 1.0), 0.0085 * sin(t * 1.5));
		// vines at both sides sway, more the further they hang from the piano
		float sideways = smoothstep(0.330, 0.500, abs(uv.x - 0.5)) * smoothstep(0.46, 0.66, uv.y);
		at += sideways * vec2(0.0034 * sin(t * 1.15 + uv.y * 7.0), 0.0060 * sin(t * 0.85 + uv.x * 11.0));
	} else if (part > 0.5) {
		// heat shimmers over the burning crack
		vec2 h = (uv - vec2(0.352, 0.350)) * vec2(1.68, 1.0);
		at.x += exp(-dot(h, h) * 90.0) * 0.0016 * sin(uv.y * 190.0 - t * 7.0);
	}
	at = clamp(at, 0.0005, 0.9995);
	vec4 src = flixel_texture2D(bitmap, at);
	vec3 c = src.rgb;
	float frame = floor(t * 12.0);
	float l = dot(c, vec3(0.299, 0.587, 0.114));

	if (part < 0.5) {
		// real TV static: every frame shows another piece of the picture's own static, lit the way the sky is here
		vec2 jump = vec2(hash(vec2(frame, 3.0)), hash(vec2(frame, 8.0)));
		vec2 q = vec2(fract(uv.x * (step(0.5, hash(vec2(frame, 5.0))) * 2.0 - 1.0) + jump.x), 0.004 + mod(uv.y + jump.y, 0.165));
		float here = 0.62 + 0.50 * clamp(uv.y * 2.836, 0.0, 1.0), there = 0.62 + 0.50 * q.y * 2.836;
		vec3 live = flixel_texture2D(bitmap, q).rgb / there * here;
		vec2 g = vec2(uv.x - 0.4925, uv.y - 0.3946);
		float glow = exp(-abs(g.y) / 0.17) * exp(-g.x * g.x / 0.09);
		live = 1.0 - (1.0 - clamp(live, 0.0, 1.0)) * (1.0 - glow * vec3(0.95, 0.34, 0.74));
		c = mix(c, live, flick);
		vec2 d = (uv - vec2(0.4925, 0.40)) * vec2(1.3, 2.6);
		c += vec3(0.60, 0.10, 0.38) * exp(-dot(d, d) * 7.0) * (0.16 + 0.05 * sin(t * 1.1) + 0.16 * pulse);
	} else if (part < 1.5) {
		// the crack through the house burns
		vec2 d = (uv - vec2(0.352, 0.385)) * vec2(1.68, 1.0);
		float burn = exp(-dot(d, d) * 110.0) * (0.70 + 0.30 * sin(t * 2.3) * sin(t * 3.7 + 1.0) + 0.18 * hash(vec2(frame, 2.0)) * flick);
		c += vec3(1.0, 0.16, 0.05) * burn * (0.38 + 0.45 * pulse) * src.a * smoothstep(0.03, 0.30, l);
	} else {
		// bright edges flare on the beat; the crystal glows slowly by itself
		float edge = smoothstep(0.45, 0.95, max(c.r, c.b));
		c += c * edge * 0.16 * pulse;
		vec2 d = (at - vec2(0.493, 0.365)) * vec2(1.68, 1.0);
		c += c * vec3(1.0, 0.35, 0.95) * exp(-dot(d, d) * 55.0) * (0.14 + 0.12 * sin(t * 1.6) + 0.28 * pulse);
	}

	// red: pinks and purples drain to blood and ember
	vec3 blood = vec3(c.r * 1.08 + c.b * 0.10, c.g * 0.62 + l * 0.04, c.b * 0.34);
	c = mix(c, blood * (part < 0.5 ? 0.62 : 0.84), mood);
	c *= part < 0.5 ? 0.78 : (part < 1.5 ? 0.84 : 0.88);
	gl_FragColor = vec4(clamp(c, 0.0, 1.0) * step(0.001, src.a), src.a);
}
