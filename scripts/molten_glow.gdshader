// The heat in a molten scar, added over its crust. The picture (sprites/molten_heat.png, made by
// tools/make_molten.py) says where the cracks are and how hot each spot was struck; each quad's
// colour carries its own numbers: r = heat (1 just struck, 0 cold), g and b = where on the strip it
// starts and how much it covers, a = the white flash as the newest rod lands (at the far end).
shader_type canvas_item;
render_mode unshaded, blend_add;

varying vec4 scar;

void vertex() {
	scar = COLOR;
	COLOR = vec4(1.0);
}

// the colour of rock at temperature t: dull red, orange, yellow-white
vec3 ember(float t) {
	return vec3(smoothstep(0.03, 0.5, t), 0.72 * smoothstep(0.28, 1.05, t), 0.45 * smoothstep(0.75, 1.25, t));
}

void fragment() {
	vec3 s = texture(TEXTURE, UV).rgb;  // distance to a crack, struck heat, unevenness
	float heat = scar.r;
	float at = (UV.x - scar.g) * 16.0;  // along it, in half-widths; the end rods landed 2 in from the quad's ends
	float far = scar.b * 16.0 - 2.0;
	float past = max(max(2.0 - at, at - far), 0.0);
	float across = abs(UV.y - 0.5) * 4.0;
	float ends = 1.0 - smoothstep(0.1, 0.95, past * (0.7 + 0.6 * s.b));
	float swell = 0.92 + 0.08 * sin(TIME * 1.7 + s.b * 14.0 + UV.x * 40.0);
	// it cools from the edges inwards, and the cracks close up as it goes
	float struck = s.g * ends;
	float temp = heat * struck * (0.75 + 0.5 * s.b) * swell;
	float width = 0.05 + 0.34 * heat * heat * struck;
	float crack = 1.0 - smoothstep(width * 0.3, width, s.r);
	vec3 col = ember(temp * 1.35) * crack;
	// the plates glow a dull red while they're hot, and the ground round about catches the light
	col += vec3(0.42, 0.06, 0.01) * heat * temp * (0.4 + 0.8 * s.b) * (1.0 - crack);
	float near = max(0.0, 1.0 - length(vec2(past, across)) * 0.5);
	col += vec3(0.2, 0.055, 0.012) * heat * near * near;
	float flash = max(0.0, 1.0 - length(vec2(at - far, across)) * 0.5);
	col += vec3(1.0, 0.8, 0.5) * scar.a * flash * sqrt(flash);
	COLOR = vec4(col, 1.0);
}
