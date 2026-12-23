// A forcefield over a giant (see EnergyShield): a faint skin that is brightest at its rim, with ripples
// where shots land on it. Unshaded and added to what's below, so it glows in the dark.
shader_type canvas_item;
render_mode unshaded, blend_add;

uniform vec2 half_size = vec2(115.0, 76.0);  // map units from the middle to the rim
uniform vec4 tint : source_color = vec4(1.0, 0.66, 0.25, 1.0);
uniform float left = 1.0;     // how much of it is left, 0 to 1
uniform float level = 1.0;    // fading in or out
uniform vec4 blows[6];        // where the last few shots landed (x, y in map units), how long ago (s), how hard

varying vec2 at;

void vertex() {
	at = VERTEX;
}

float wave(vec2 p, float t) {
	return sin(p.x * 0.11 + t * 1.3) * sin(p.y * 0.13 - t * 0.9) + sin((p.x + p.y) * 0.07 - t * 0.7);
}

void fragment() {
	vec2 q = abs(at) / half_size;
	float r = pow(pow(q.x, 3.2) + pow(q.y, 3.2), 1.0 / 3.2);  // a rounded box: 1 at the rim
	float inside = 1.0 - smoothstep(0.985, 1.0, r);
	float rim = smoothstep(0.80, 0.985, r);
	float shimmer = 0.5 + 0.25 * wave(at, TIME);
	float worn = 1.0 - left;
	float flick = 1.0 - worn * worn * 0.6 * step(0.5, fract(TIME * 7.0 + sin(TIME * 23.0)));  // it stutters as it fails
	float glow = (0.012 + 0.025 * shimmer + rim * rim * (0.16 + 0.14 * shimmer)) * (0.45 + 0.55 * left) * flick;
	for (int i = 0; i < 6; i++) {
		float age = blows[i].z;
		if (age > 0.9) continue;
		float d = distance(at, blows[i].xy);
		float fade = 1.0 - age / 0.9;
		float ring = 1.0 - smoothstep(0.0, 7.0, abs(d - age * 85.0));
		float burst = 1.0 - smoothstep(0.0, 26.0, d);
		// a net of cells lights up round the blow
		vec2 g = vec2(at.x + at.y * 0.577, at.y * 1.155) / 9.0;
		vec2 f = abs(fract(g) - 0.5);
		float net = smoothstep(0.34, 0.5, max(f.x, f.y)) * (1.0 - smoothstep(8.0, 48.0, d));
		glow += fade * fade * blows[i].w * (ring * 0.35 + burst * 0.55 + net * 0.4);
	}
	COLOR = vec4(mix(tint.rgb, vec3(1.0), clamp(glow * 0.45, 0.0, 0.5)) * glow * inside * level, 1.0);
}
