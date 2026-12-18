#pragma header
uniform float iTime;
uniform float glitch;
void main() {
	vec2 uv = openfl_TextureCoordv;
	vec4 c = flixel_texture2D(bitmap, uv);
	vec2 px = 5.0 / openfl_TextureSize;
	float e = 0.0;
	e = max(e, c.a - flixel_texture2D(bitmap, uv + vec2(px.x, 0.0)).a);
	e = max(e, c.a - flixel_texture2D(bitmap, uv - vec2(px.x, 0.0)).a);
	e = max(e, c.a - flixel_texture2D(bitmap, uv + vec2(0.0, px.y)).a);
	e = max(e, c.a - flixel_texture2D(bitmap, uv - vec2(0.0, px.y)).a);
	e = clamp(e, 0.0, 1.0);
	vec3 body = c.rgb;                       // the sheet is already dark, with glowing eyes
	vec3 rim = vec3(0.32, 0.38, 0.8) * (0.55 + 0.45 * sin(iTime * 2.5) + glitch * 0.6);
	gl_FragColor = vec4(mix(body, rim, e), c.a);
}
