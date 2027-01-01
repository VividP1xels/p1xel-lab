#pragma header
// On the room picture itself: light beams and dust from the window, an unsteady lamp,
// and, once it turns red, walls that breathe and grow veins.
uniform float iTime;
uniform float mood;  // 0 = lamp light, 1 = red
uniform float pulse; // beat hit, 0..1
uniform float flick; // how unsteady the lamp is, 0..1

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

float dust(vec2 p, float size, float t) {
	p += vec2(sin(t * 0.13 + p.y * 2.0) * 0.4 + t * 0.10, t * 0.07);
	vec2 cell = floor(p);
	vec2 at = 0.5 + 0.34 * vec2(sin(t * 0.5 + hash(cell) * 40.0), cos(t * 0.37 + hash(cell + 7.0) * 40.0));
	float twinkle = 0.55 + 0.45 * sin(t * 1.3 + hash(cell + 3.0) * 30.0);
	return step(0.45, hash(cell + 11.0)) * (1.0 - smoothstep(0.0, size, length(fract(p) - at))) * twinkle;
}

void main() {
	vec2 uv = openfl_TextureCoordv;
	float t = mod(iTime, 600.0);
	float wall = 1.0 - smoothstep(0.66, 0.76, uv.y);

	// breathing walls
	float breath = sin(t * 1.9) * 0.6 + pulse * 0.9;
	vec2 away = uv - vec2(0.5, 0.45);
	vec2 swell = away * sin(uv.x * 9.0 + t * 0.9) * sin(uv.y * 8.0 - t * 0.7) * 0.030 * breath;
	swell += vec2(sin(uv.y * 21.0 + t * 1.7), cos(uv.x * 17.0 + t * 1.3)) * 0.0016;
	vec2 q = clamp(uv + swell * mood * mix(0.35, 1.0, wall), 0.001, 0.999);
	vec4 src = flixel_texture2D(bitmap, q);
	vec3 c = src.rgb;

	// lamp: mostly steady, sometimes dips
	float dip = smoothstep(0.62, 0.9, noise(vec2(t * 7.0, 1.5))) * flick;
	vec2 fromLamp = (uv - vec2(0.719, 0.51)) * vec2(1.733, 1.0);
	float lamp = exp(-dot(fromLamp, fromLamp) * 9.0);
	float halo = exp(-dot(fromLamp, fromLamp) * 70.0);
	float night = 1.0 - mood;
	c *= 1.0 - night * dip * (0.25 + 0.5 * lamp);
	vec3 lampColor = mix(vec3(1.0, 0.62, 0.28), vec3(1.0, 0.10, 0.06), mood);
	c += lampColor * (lamp * 0.07 + halo * 0.16) * (1.0 - dip * 0.8) * (1.0 + 0.6 * pulse * mood);

	// beams falling from the window onto the floor
	float down = (uv.y - 0.40) / 0.40;
	float across = (uv.x - (0.205 - 0.115 * down)) / mix(0.040, 0.115, clamp(down, 0.0, 1.0));
	float beam = (1.0 - smoothstep(0.25, 1.0, abs(across))) * smoothstep(-0.30, 0.10, down) * (1.0 - smoothstep(0.70, 1.25, down));
	float rays = 0.50 + 0.32 * noise(vec2(across * 4.0 + t * 0.10, t * 0.13)) + 0.28 * noise(vec2(across * 11.0 - t * 0.16, 4.0));
	// a second, fainter fan of light reaching across the room
	float over = (uv.y - 0.36) / 0.46;
	float fan = (uv.x - (0.215 + 0.25 * over)) / mix(0.030, 0.150, clamp(over, 0.0, 1.0));
	float shaft = (1.0 - smoothstep(0.30, 1.0, abs(fan))) * smoothstep(-0.10, 0.20, over) * (1.0 - smoothstep(0.55, 1.15, over));
	shaft *= 0.25 + 1.1 * smoothstep(0.35, 0.75, noise(vec2(fan * 5.0 + 3.0, t * 0.10)));
	beam = max(beam, shaft * 0.75);
	float fog = 0.70 + 0.45 * noise(uv * vec2(9.0, 7.0) + vec2(t * 0.11, -t * 0.06));
	vec3 beamColor = mix(vec3(0.42, 0.58, 0.86), vec3(0.95, 0.10, 0.05), mood);
	c += beamColor * beam * rays * fog * 0.36;

	// dust, only where light catches it
	vec2 d = uv * vec2(1.733, 1.0);
	float motes = dust(d * 16.0, 0.075, t) + dust(d * 27.0 + 5.0, 0.085, t * 1.3) * 0.7 + dust(d * 9.0 + 9.0, 0.05, t * 0.8);
	c += motes * (beamColor * 1.1 * beam + lampColor * 0.6 * lamp + 0.05);

	// veins creeping in from the edges while it is red
	vec2 v = uv * vec2(13.0, 8.0) + vec2(noise(uv * 9.0), noise(uv * 9.0 + 20.0)) * 2.6;
	float line = 1.0 - abs(noise(v) * 2.0 - 1.0);
	float fine = 1.0 - abs(noise(v * 2.3 + 8.0) * 2.0 - 1.0);
	float reach = smoothstep(0.10, 0.50, length(away * vec2(1.0, 1.1)) + 0.07 * breath);
	float vein = (smoothstep(0.90, 0.99, line) + 0.5 * smoothstep(0.92, 0.99, fine)) * reach * wall * mood;
	c = mix(c, vec3(0.10, 0.0, 0.01), clamp(vein * 0.62, 0.0, 1.0));

	gl_FragColor = vec4(clamp(c, 0.0, 1.0) * src.a, src.a);
}
