#pragma header
uniform float iTime;
uniform float amount;
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

void main() {
	vec2 uv = openfl_TextureCoordv;
	float t = floor(iTime * 24.0);
	float blk = floor(uv.y * 18.0);
	if (hash(vec2(blk, t)) < amount * 0.6) uv.x += (hash(vec2(t, blk)) - 0.5) * 0.12 * amount;
	float off = 0.012 * amount;
	vec4 c = texture2D(bitmap, uv);
	c.r = texture2D(bitmap, uv + vec2(off, 0.0)).r;
	c.b = texture2D(bitmap, uv - vec2(off, off * 0.5)).b;
	if (hash(vec2(t, 7.0)) < amount * 0.15) c.rgb = vec3(c.a) - c.rgb;
	gl_FragColor = c;
}
