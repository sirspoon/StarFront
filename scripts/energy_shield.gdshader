// A forcefield over a giant (see EnergyShield): a faint edge until something hits it, then it flashes and
// arcs crackle out from the blow. Unshaded and added to what's below, so it glows in the dark.
shader_type canvas_item;
render_mode unshaded, blend_add;

uniform vec2 half_size = vec2(115.0, 76.0);  // map units from the middle to the rim
uniform vec4 tint : source_color = vec4(0.25, 0.6, 1.0, 1.0);
uniform float left = 1.0;     // how much of it is left, 0 to 1
uniform float level = 1.0;    // fading in or out
uniform vec4 blows[6];        // where the last few shots landed (x, y in map units), how long ago (s), how hard

varying vec2 at;

void vertex() {
	at = VERTEX;
}

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

// thin crooked arcs running out from a point (p: from there), jumping about
float arcs(vec2 p, float t, float seed) {
	float beat = floor(t * 20.0) + seed;
	float d = length(p) + 0.01;
	float jag = (noise(vec2(d * 0.11, beat * 7.3)) - 0.5) * 0.7 + (noise(vec2(d * 0.45, beat * 3.1)) - 0.5) * 0.16;
	float turn = atan(p.y, p.x) / TAU * 7.0 + jag + hash(vec2(beat, 1.7));
	float lane = floor(turn);
	float off = abs(fract(turn) - 0.5) / 7.0 * TAU * d;  // map units from the middle of the nearest arc
	float reach = 30.0 + 80.0 * hash(vec2(mod(lane, 7.0), beat));
	return (1.0 - smoothstep(0.3, 1.3, off)) * (1.0 - smoothstep(reach * 0.6, reach, d));
}

void fragment() {
	vec2 q = abs(at) / half_size;
	float r = pow(pow(q.x, 3.2) + pow(q.y, 3.2), 1.0 / 3.2);  // a rounded box: 1 at the rim
	float inside = 1.0 - smoothstep(0.985, 1.0, r);
	float rim = smoothstep(0.82, 0.985, r);
	// left alone it's faint: a thin bright edge with a soft glow inside it, and a slow shimmer drifting over the rest
	float edge = smoothstep(0.93, 0.965, r);
	float drift = noise(at * 0.05 + vec2(mod(TIME, 600.0) * 0.6));
	float glow = edge * (0.3 + 0.2 * drift) + rim * rim * (0.1 + 0.1 * drift) + 0.035 * drift;
	// a blow lights all of it for a moment, brightest where it landed, with arcs running out from there
	for (int i = 0; i < 6; i++) {
		float age = blows[i].z;
		if (age > 1.2) continue;
		float d = distance(at, blows[i].xy);
		float hard = blows[i].w;
		float quick = exp(-age * 4.5);
		float slow = 1.0 - age / 1.2;
		float near = 1.0 - smoothstep(0.0, 40.0 + 70.0 * hard, d);
		float bolt = arcs(at - blows[i].xy, mod(TIME, 60.0), float(i) * 13.0);
		float ring = 1.0 - smoothstep(0.0, 6.0, abs(d - age * 150.0));
		glow += hard * quick * (rim * 0.75 + 0.1);
		glow += hard * slow * slow * (near * near * 0.5 + bolt * 1.3 + ring * near * 0.4);
	}
	float worn = 1.0 - left;
	glow *= 1.0 - worn * worn * 0.5 * step(0.5, fract(TIME * 7.0 + sin(TIME * 23.0)));  // it stutters as it fails
	COLOR = vec4(mix(tint.rgb, vec3(0.85, 0.95, 1.0), clamp(glow * 0.6, 0.0, 0.75)) * glow * inside * level, 1.0);
}
