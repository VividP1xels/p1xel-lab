#pragma header
uniform float iTime;
uniform float glitch;
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

void main() {
	vec2 uv = openfl_TextureCoordv;
	float t = floor(iTime * 20.0);
	float row = floor(uv.y * openfl_TextureSize.y / 10.0);
	if (hash(vec2(row, t)) < 0.06 + glitch * 0.4)
		uv.x += (hash(vec2(t, row)) - 0.5) * (8.0 + glitch * 40.0) / openfl_TextureSize.x;
	vec4 c = flixel_texture2D(bitmap, uv);
	float off = (2.0 + glitch * 10.0) / openfl_TextureSize.x;
	float r = flixel_texture2D(bitmap, uv + vec2(off, 0.0)).r;
	float b = flixel_texture2D(bitmap, uv - vec2(off, 0.0)).b;
	vec3 col = vec3(r, c.g, b) / max(c.a, 0.0001);   // the sheet is already grey and red
	col += (hash(uv * 300.0 + iTime) - 0.5) * 0.18;
	col = clamp(col, 0.0, 1.0);
	gl_FragColor = vec4(col * c.a, c.a);
}
