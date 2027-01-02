#pragma header
// On each puppet: an edge light from the glow on the horizon, so they sit in the picture.
// The drawing itself is not moved or redrawn.
uniform float side;  // which side of the picture the light is on: -1 left, 1 right
uniform float warm;  // 0 = pink glow, 1 = a redder one
uniform float mood;  // 0 = pink, 1 = red
uniform float pulse; // beat hit, 0..1

float solid(vec2 p) {
	return texture2D(bitmap, p).a;
}

void main() {
	vec2 uv = openfl_TextureCoordv;
	vec4 c = flixel_texture2D(bitmap, uv);
	vec2 px = 1.0 / openfl_TextureSize;
	vec2 dir = vec2(side, -0.55) * px;
	float open = 3.0 - solid(uv + dir * 2.0) - solid(uv + dir * 4.5) - solid(uv + dir * 7.5);
	float behind = 2.0 - solid(uv - dir * 3.0) - solid(uv - dir * 7.0);
	vec3 light = mix(mix(vec3(0.95, 0.24, 0.78), vec3(1.0, 0.30, 0.52), warm), vec3(1.0, 0.13, 0.07), mood);
	float l = dot(c.rgb, vec3(0.299, 0.587, 0.114));
	c.rgb += light * c.a * open / 3.0 * (0.34 + 0.9 * l) * (1.0 + 0.5 * mood + 0.6 * pulse);
	c.rgb *= 1.0 - 0.22 * behind;
	c.rgb *= mix(vec3(0.96, 0.85, 0.92), vec3(0.96, 0.87, 0.85), mood); // the pink air tints them too
	gl_FragColor = vec4(min(c.rgb, vec3(c.a)), c.a);
}
