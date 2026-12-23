// The air shaking over fresh molten ground: what's already drawn there (ground, men, smoke), seen
// through rising ripples. Each quad's colour carries its own numbers: r = how strong (1 just struck,
// 0 none), g = the scar's length over the quad's height. Its UV runs along the scar and across it.
shader_type canvas_item;
render_mode unshaded;

uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear;
uniform float zoom = 1.0;

varying vec4 haze;
varying vec2 ground;

void vertex() {
	haze = COLOR;
	COLOR = vec4(1.0);
	ground = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	// ripples a few map units across, drifting up the screen, each set at its own pace
	float t = TIME;
	vec2 p = ground;
	float a = sin(p.y * 0.42 + t * 7.0 + 2.2 * sin(p.x * 0.13 + t * 1.3));
	float b = sin(p.y * 0.23 + p.x * 0.19 + t * 4.6 + 1.7 * sin(p.x * 0.31 - t * 1.9));
	float c = sin(p.x * 0.37 - p.y * 0.11 + t * 3.1);
	// strongest over the middle, nothing at the quad's edges
	float along = min(UV.x, 1.0 - UV.x) * haze.g * 2.0;
	float edge = smoothstep(0.0, 0.7, along) * smoothstep(0.0, 0.7, 1.0 - abs(UV.y - 0.5) * 2.0);
	vec2 shift = vec2(a * 0.65 + b * 0.35, c * 0.4) * 1.5 * haze.r * edge;  // map units
	COLOR = vec4(textureLod(screen, SCREEN_UV + shift * zoom * SCREEN_PIXEL_SIZE, 0.0).rgb, step(0.001, haze.r * edge));
}
