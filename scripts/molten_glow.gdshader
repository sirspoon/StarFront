// The heat in a rod's crater, added over its crust. The picture (sprites/crater_heat.png, made by
// tools/make_craters.py) says where the cracks are and how hot each spot was struck; each quad's
// colour carries its own numbers, so a whole row of craters is one batch: r = heat (1 just
// struck, 0 cold), g = seed, b = the white flash of the first moments.
shader_type canvas_item;
render_mode unshaded, blend_add;

varying vec3 crater;

void vertex() {
	crater = COLOR.rgb;
	COLOR = vec4(1.0);
}

// the colour of rock at temperature t: dull red, orange, yellow-white
vec3 ember(float t) {
	return vec3(smoothstep(0.03, 0.5, t), 0.72 * smoothstep(0.28, 1.05, t), 0.45 * smoothstep(0.75, 1.25, t));
}

void fragment() {
	vec3 s = texture(TEXTURE, UV).rgb;  // distance to a crack, struck heat, unevenness
	float heat = crater.r;
	float d = length(fract(UV * 2.0) - 0.5) * 2.0;  // (four craters to the sheet)
	float swell = 0.92 + 0.08 * sin(TIME * 1.7 + s.b * 14.0 + crater.g * 40.0);
	// it cools from the rim inwards, and the cracks close up as it goes
	float temp = heat * s.g * (0.75 + 0.5 * s.b) * swell;
	float width = 0.05 + 0.34 * heat * heat * s.g;
	float crack = 1.0 - smoothstep(width * 0.3, width, s.r);
	vec3 col = ember(temp * 1.35) * crack;
	// the plates glow a dull red while they're hot, and the ground round about catches the light
	col += vec3(0.42, 0.06, 0.01) * heat * temp * (0.4 + 0.8 * s.b) * (1.0 - crack);
	float near = max(0.0, 1.0 - d);
	col += vec3(0.2, 0.055, 0.012) * heat * near * near;
	col += vec3(1.0, 0.8, 0.5) * crater.b * near * sqrt(near);  // the strike's own flash
	COLOR = vec4(col, 1.0);
}
