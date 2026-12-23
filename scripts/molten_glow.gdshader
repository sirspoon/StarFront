// The heat in a molten scar, added over its crust. The picture (sprites/molten_heat.png, made by
// tools/make_molten.py) says where the cracks are and how hot each spot was struck; each strip's
// colour carries its own numbers: r = heat (1 just struck, 0 cold), g and b = where on the strip it
// starts and how much it covers, a = the white flash as the newest rod lands (at the far end).
// For the first few seconds it's still liquid: the melt creeps along the scar and bubbles.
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

vec2 rand2(vec2 c) {
	vec3 q = fract(vec3(c.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yzx + 33.33);
	return fract((q.xx + q.yz) * q.zy);
}

void fragment() {
	vec3 s = texture(TEXTURE, UV).rgb;  // distance to a crack, struck heat, unevenness
	float heat = scar.r;
	float melt = smoothstep(0.62, 0.95, heat) * smoothstep(0.1, 0.4, s.g);  // liquid at first, setting from the edges
	if (melt > 0.0) {
		// the melt creeps along, winding, faster down the middle. Two copies slide along half a
		// beat apart, each fading out before it jumps back, so it never seems to repeat; as it
		// sets they slide less and less, back to the cracks in the crust below
		vec2 flow = vec2(0.030 + 0.022 * sin(UV.y * 19.0 + UV.x * 23.0), 0.050 * sin(UV.x * 61.0 + TIME * 0.35)) * melt;
		float beat = TIME * 0.42;
		float k1 = fract(beat);
		float k2 = fract(beat + 0.5);
		vec2 m1 = texture(TEXTURE, UV - flow * (k1 - 0.5)).rb;
		vec2 m2 = texture(TEXTURE, UV - flow * (k2 - 0.5)).rb;
		vec2 m = mix(m1, m2, abs(k1 - 0.5) * 2.0);
		s.rb = mix(s.rb, m, min(1.0, melt * 3.0));
	}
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
	if (melt > 0.0) {
		// bubbles: one at a time in each patch of melt, swelling up dark-skinned and then bursting bright
		vec2 g = vec2(UV.x * 16.0, UV.y * 4.0) * 3.4;
		vec2 id = floor(g);
		vec2 rnd = rand2(id);
		float clock = TIME * (0.45 + 0.5 * rnd.x) + rnd.y * 7.0;
		vec2 spot = rand2(id + floor(clock) * 17.0);
		float life = fract(clock) * 1.6;  // it rests a while between bubbles
		float size = (0.14 + 0.13 * spot.x) * smoothstep(0.0, 0.8, life);
		float d = length(fract(g) - 0.3 - 0.4 * spot) / max(size, 0.01);
		float up = step(life, 0.85) * smoothstep(0.0, 0.25, life);
		float skin = (1.0 - smoothstep(0.75, 1.0, d)) * up;
		float rim = smoothstep(0.55, 0.9, d) * (1.0 - smoothstep(0.95, 1.25, d)) * up;
		float burst = clamp((life - 0.85) / 0.3, 0.0, 1.0);  // the pop: a ring running outwards
		float ring = (1.0 - smoothstep(0.0, 0.35, abs(d - 0.6 - burst * 0.9))) * step(0.85, life) * (1.0 - burst);
		float wet = melt * struck;
		col = mix(col, ember(temp * 0.75), skin * 0.75 * min(1.0, wet * 1.5));
		col += (vec3(1.0, 0.72, 0.28) * rim * 0.7 + vec3(1.0, 0.85, 0.5) * ring) * wet;
	}
	// the plates glow a dull red while they're hot, and the ground round about catches the light
	col += vec3(0.42, 0.06, 0.01) * heat * temp * (0.4 + 0.8 * s.b) * (1.0 - crack);
	float near = max(0.0, 1.0 - length(vec2(past, across)) * 0.5);
	col += vec3(0.2, 0.055, 0.012) * heat * near * near;
	float flash = max(0.0, 1.0 - length(vec2(at - far, across)) * 0.5);
	col += vec3(1.0, 0.8, 0.5) * scar.a * flash * sqrt(flash);
	COLOR = vec4(col, 1.0);
}
