#pragma header
// The whole game picture: bloom with a red film halo, light streaks, shockwave, lens
// colour split, zoom blur, filmic colour, tunnel vision, grain, tape wear and glitch.
uniform float iTime;
uniform float amount; // glitch, 0..1
uniform float pulse;  // beat hit, 0..1
uniform float mood;   // 0 = lamp light, 1 = red
uniform float tape;   // worn-out video tape, 0..1
uniform float fear;   // the dark closes in, 0..1
uniform float shock;  // 1 at a big hit, falling to 0

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

vec2 dots() { // how many pixels the picture really has, so grain and sharpening fit every screen
	return max(openfl_TextureSize, vec2(640.0, 360.0));
}

vec3 pic(vec2 p) {
	return texture2D(bitmap, clamp(p, 0.001, 0.999)).rgb;
}

vec3 bright(vec2 p) {
	vec3 c = pic(p);
	float m = max(c.r, max(c.g, c.b));
	return c * smoothstep(0.55, 1.0, m);
}

vec3 film(vec3 x) {
	return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

void main() {
	vec2 uv = openfl_TextureCoordv;
	vec2 screen = uv;
	float frame = floor(mod(iTime, 60.0) * 24.0);
	vec2 mid = uv - 0.5;
	float edge = dot(mid, mid);

	// tape: a slow sway, the picture slipping in its gate, and a torn band crawling up
	float band = fract(uv.y + iTime * 0.11);
	float tear = smoothstep(0.0, 0.02, band) * (1.0 - smoothstep(0.02, 0.07, band));
	uv.x += tape * (sin(uv.y * 9.0 + iTime * 2.1) * 0.0005 + tear * (hash(vec2(floor(uv.y * 240.0), frame)) - 0.5) * 0.016);
	uv += (vec2(hash(vec2(frame, 1.0)), hash(vec2(frame, 2.0))) - 0.5) * 0.0003 * tape;

	// glitch: blocks of lines jump sideways
	float block = floor(uv.y * 18.0);
	float jump = step(hash(vec2(block, frame)), amount * 0.6);
	uv.x += jump * (hash(vec2(frame, block)) - 0.5) * 0.12 * amount;

	// shockwave: a ring of bent light rolling out from the middle
	vec2 spot = mid * vec2(1.778, 1.0);
	float away = length(spot);
	float ring = away - (1.0 - shock) * 1.35;
	float wave = exp(-ring * ring * 90.0) * shock;
	uv -= spot / max(away, 0.001) * wave * 0.055;

	// lens: kicks on the beat, colours split and smear towards the edges
	uv -= mid * edge * 0.06 * pulse;
	vec2 split = mid * edge * (0.005 + 0.018 * pulse) + mid * (0.05 * wave + 0.012 * shock) + vec2(0.011 * amount + 0.0015 * max(tape - 0.7, 0.0), 0.0);
	vec3 a = pic(uv + split), b = pic(uv), d = pic(uv - split), e = pic(uv + split * 0.5), f = pic(uv - split * 0.5);
	vec3 c = vec3((a.r * 2.0 + e.r) / 3.0, (b.g * 2.0 + e.g * 0.5 + f.g * 0.5) / 3.0, (d.b * 2.0 + f.b) / 3.0);

	// keep lines crisp: push each pixel away from its neighbours
	vec2 px = 1.0 / dots();
	vec3 round4 = (pic(uv + vec2(px.x, 0.0)) + pic(uv - vec2(px.x, 0.0)) + pic(uv + vec2(0.0, px.y)) + pic(uv - vec2(0.0, px.y))) * 0.25;
	c = max(c + clamp((b - round4) * 0.55, -0.12, 0.12), 0.0);

	// bloom: twelve samples on a spiral, turned a little per pixel so it melts together
	vec3 glow = vec3(0.0);
	float turn = hash(floor(screen * dots())) * 6.283;
	for (int i = 0; i < 12; i++) {
		float k = float(i) + 0.5;
		float g = k * 2.39996 + turn;
		float far = sqrt(k / 12.0);
		glow += bright(uv + vec2(cos(g), sin(g) * 1.778) * far * 0.034) * (1.25 - far);
	}
	glow /= 7.0;
	vec3 streak = vec3(0.0);
	for (int i = 0; i < 6; i++) {
		float off = (float(i) + fract(turn * 7.3)) / 6.0;
		streak += (bright(uv + vec2(off * 0.15, 0.0)) + bright(uv - vec2(off * 0.15, 0.0))) * (1.0 - off) * 0.5;
	}
	c += glow * vec3(0.40, 0.31, 0.29) * (1.0 + 0.9 * pulse);
	c += streak * mix(vec3(0.02, 0.035, 0.07), vec3(0.10, 0.012, 0.012), mood) * (0.5 + pulse + 2.0 * shock);

	// colour: cold shadows and warm lights first, deep blood red later, both on a film curve
	float l = dot(c, vec3(0.299, 0.587, 0.114));
	vec3 night = mix(vec3(l), c, 1.10) * mix(vec3(0.92, 0.94, 1.14), vec3(1.06, 0.985, 0.92), smoothstep(0.02, 0.5, l));
	vec3 blood = mix(c, vec3(l * 1.5, l * 0.38, l * 0.34), 0.24) * 1.18;
	c = film(mix(night, blood, mood) * 0.90);
	c += mix(vec3(0.0, 0.006, 0.014), vec3(0.016, 0.0, 0.002), mood);

	// vignette; in the quiet part the dark closes in and beats like a heart
	c *= 1.0 - smoothstep(0.10, 0.62, edge) * 0.70;
	float hole = length(spot * vec2(0.72, 1.0)) + sin(atan(spot.y, spot.x) * 5.0 + iTime * 0.7) * 0.018;
	c *= 1.0 - fear * 0.90 * smoothstep(0.34 - 0.07 * pulse, 0.74 - 0.10 * pulse, hole);

	// grain that lives in the shadows, scan lines, old film flicker and a stray scratch
	c += (hash(floor(screen * dots()) + frame * 7.0) - 0.5) * (0.018 + 0.030 * tape) * (1.15 - l);
	c *= 1.0 - 0.025 * tape * (0.5 + 0.5 * sin(screen.y * 2261.9));
	c *= 1.0 - 0.035 * tape * hash(vec2(frame, 9.0));
	float scratch = step(0.93, hash(vec2(floor(frame / 3.0), 5.0)));
	c += scratch * tape * 0.07 * (1.0 - smoothstep(0.0, 0.0012, abs(screen.x - hash(vec2(floor(frame / 3.0), 6.0)))));
	c += tape * tear * 0.04;

	gl_FragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
}
