#pragma header
// One pass over the game picture: bloom, lens colour split, film grain, tape wobble,
// vignette, red grade and glitch. Ten texture reads, to stay light on phones.
uniform float iTime;
uniform float amount; // glitch, 0..1
uniform float pulse;  // beat hit, 0..1
uniform float mood;   // 0 = lamp light, 1 = red
uniform float tape;   // worn-out video tape, 0..1

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

vec3 pic(vec2 p) {
	return texture2D(bitmap, clamp(p, 0.001, 0.999)).rgb;
}

vec3 glow(vec2 p) {
	vec3 c = pic(p);
	return c * smoothstep(0.45, 0.95, max(c.r, max(c.g, c.b)));
}

void main() {
	vec2 uv = openfl_TextureCoordv;
	float frame = floor(mod(iTime, 60.0) * 24.0);
	vec2 mid = uv - 0.5;
	float edge = dot(mid, mid);

	// tape: a slow sway, plus a torn band crawling up
	float band = fract(uv.y + iTime * 0.11);
	float tear = smoothstep(0.0, 0.02, band) * (1.0 - smoothstep(0.02, 0.07, band));
	uv.x += tape * (sin(uv.y * 9.0 + iTime * 2.1) * 0.0011 + tear * (hash(vec2(floor(uv.y * 240.0), frame)) - 0.5) * 0.02);

	// glitch: blocks of lines jump sideways
	float block = floor(uv.y * 18.0);
	if (hash(vec2(block, frame)) < amount * 0.6) uv.x += (hash(vec2(frame, block)) - 0.5) * 0.12 * amount;

	// lens: the picture kicks out a touch on the beat, colours split towards the edges
	uv -= mid * edge * 0.05 * pulse;
	vec2 split = mid * edge * (0.014 + 0.02 * pulse) + vec2(0.011 * amount + 0.0006 * tape, 0.0);
	vec3 c = vec3(pic(uv + split).r, pic(uv).g, pic(uv - split).b);

	// bloom
	vec2 r = vec2(0.0075, 0.0133);
	vec3 b = glow(uv + r * vec2(1.0, 0.0)) + glow(uv - r * vec2(1.0, 0.0)) + glow(uv + r * vec2(0.0, 1.0)) + glow(uv - r * vec2(0.0, 1.0));
	b += glow(uv + r * vec2(1.7, 1.7)) + glow(uv + r * vec2(-1.7, 1.7)) + glow(uv - r * vec2(1.7, 1.7));
	c += b * (0.085 + 0.05 * pulse);

	// grade: cool, lifted shadows by lamp light; crushed blood red later
	float l = dot(c, vec3(0.299, 0.587, 0.114));
	vec3 night = mix(vec3(l), c, 1.08) + vec3(0.0, 0.004, 0.012) * (1.0 - l);
	vec3 blood = mix(c, vec3(l * 1.35, l * 0.42, l * 0.36), 0.38);
	blood = blood * blood * 0.45 + blood * 0.68;
	c = mix(night, blood, mood);

	// vignette, grain, faint scan lines
	c *= 1.0 - smoothstep(0.10, 0.62, edge) * (0.72 + 0.2 * mood);
	c += (hash(openfl_TextureCoordv * vec2(1280.0, 720.0) + frame * 7.0) - 0.5) * (0.035 + 0.05 * tape) * (1.15 - l);
	c *= 1.0 - 0.05 * tape * (0.5 + 0.5 * sin(openfl_TextureCoordv.y * 2261.9));
	c += tape * tear * 0.05;

	gl_FragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
}
