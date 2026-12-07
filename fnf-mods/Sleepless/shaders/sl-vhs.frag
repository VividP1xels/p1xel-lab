#pragma header
uniform float iTime;
uniform float amount;
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

void main() {
	vec2 uv = openfl_TextureCoordv;
	float t = iTime;
	float line = floor(uv.y * 240.0);
	float jitter = (hash(vec2(line, floor(t * 30.0))) - 0.5) * 0.0025 * amount;
	float band = fract(t * 0.08);
	float inBand = 1.0 - smoothstep(0.0, 0.035, abs(uv.y - band));
	jitter += inBand * (hash(vec2(line, t)) - 0.5) * 0.02;
	uv.x += jitter;
	float off = 0.0025 * amount;
	vec4 base = texture2D(bitmap, uv);
	float r = texture2D(bitmap, uv + vec2(off, 0.0)).r;
	float b = texture2D(bitmap, uv - vec2(off, 0.0)).b;
	vec3 col = vec3(r, base.g, b);
	col *= 0.93 + 0.07 * sin(uv.y * 900.0);
	col += ((hash(uv * 500.0 + t) - 0.5) * 0.07 * (0.6 + amount) + inBand * 0.06) * base.a;
	float l = dot(col, vec3(0.299, 0.587, 0.114));
	col = mix(vec3(l), col, 0.78);
	vec2 v = openfl_TextureCoordv - 0.5;
	col *= 1.06 - dot(v, v) * 0.7;
	gl_FragColor = vec4(min(col, vec3(base.a)), base.a);
}
