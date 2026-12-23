shader_type canvas_item;
render_mode unshaded;
// Puts a painted picture (a map tile, a repair patch or a roof) together with its height map: the sun's
// shadow of whatever stands up, falling the way the soldiers' shadows do, the shade that gathers in corners
// and hollows, and slopes lighter towards the sun than away from it.

uniform sampler2D colour_tex : filter_linear;
uniform sampler2D height_tex : filter_linear;
uniform vec2 from = vec2(0.0);  // the part of the pictures to use (they're painted with a margin, so
uniform vec2 size = vec2(1.0);  // shadows from next door reach in)
uniform vec2 unit;              // uv of one map unit
uniform float per_unit = 0.045; // height value of one map unit
uniform bool see_through = false;  // a roof: shadow falls past its edges, as see-through black
uniform float detail = 0.0;     // how much relief lighter and darker parts of the picture add (roofs)
uniform float slopes = 0.5;
uniform sampler2D land : filter_linear, repeat_disable;  // the ground's height at each cell (hilly maps)
uniform vec4 land_at = vec4(0.0);   // where this picture is on it (from, size); no hills if the size is 0
uniform vec2 land_texel;            // uv of one cell
uniform float land_top = 1.0;       // the highest ground
uniform float land_slopes = 4.2;    // how strongly hillsides are shaded
uniform float gain = 1.35;       // the pictures are painted dark; the shade takes more

const vec2 SUN = vec2(0.65, 0.76);  // as SunShadow.SUN and SLOPE
const float SLOPE = 1.1;

float h(vec2 uv) {
	return texture(height_tex, uv).r / per_unit;
}

// Hillsides: light where they face the sun, dark where they face away; tops paler and drier, hollows
// darker, so that high ground can be told from low at a glance.
vec3 hills(vec2 uv) {
	vec2 p = land_at.xy + uv * land_at.zw;
	vec2 t = land_texel;
	float z = texture(land, p).r;
	vec2 g = vec2(texture(land, p + vec2(t.x, 0.0)).r - texture(land, p - vec2(t.x, 0.0)).r,
			texture(land, p + vec2(0.0, t.y)).r - texture(land, p - vec2(0.0, t.y)).r) / 32.0;
	float round_about = 0.0;
	for (int i = 0; i < 8; i++) {
		float a = float(i) * 0.7853982;
		round_about += texture(land, p + vec2(cos(a), sin(a)) * t * 5.0).r / 8.0;
	}
	float hollow = clamp((round_about - z) / 14.0, -0.5, 1.0);
	float high = z / land_top;
	float lit = 1.0 + land_slopes * clamp(dot(g, SUN), -0.11, 0.17);
	return mix(vec3(0.66, 0.77, 0.76), vec3(1.3, 1.2, 1.0), high) * lit * (1.0 - 0.35 * hollow);
}

void fragment() {
	vec2 uv = from + UV * size;
	vec4 c = texture(colour_tex, uv);
	float here = h(uv);
	float grain = fract(sin(dot(FRAGCOORD.xy, vec2(12.9898, 78.233))) * 43758.5453);
	// shadow: is anything back towards the sun tall enough to block it?
	float shadow = 0.0;
	for (int i = 0; i < 20; i++) {
		float up = (float(i) + 0.35 + grain * 0.5) * 0.85;
		float over = h(uv - SUN * SLOPE * up * unit) - here - up;
		shadow = max(shadow, smoothstep(-0.5, 1.6, over) * smoothstep(0.1, 1.2, up));
	}
	// corners and hollows: how much of the sky things close by take
	float closed = 0.0;
	for (int i = 0; i < 8; i++) {
		float a = (float(i) + 0.5) * 0.7853982;
		vec2 d = vec2(cos(a), sin(a)) * unit;
		closed += clamp((h(uv + d * 2.0) - here) / 5.0, 0.0, 1.0) + clamp((h(uv + d * 5.5) - here) / 11.0, 0.0, 1.0);
	}
	closed = clamp(closed / 16.0 * 1.7, 0.0, 1.0);
	vec2 e = unit * 0.75;
	vec2 slope = vec2(h(uv + vec2(e.x, 0.0)) - h(uv - vec2(e.x, 0.0)), h(uv + vec2(0.0, e.y)) - h(uv - vec2(0.0, e.y))) / 1.5;
	if (detail > 0.0) {
		vec2 px = unit * 0.5;
		vec3 g = vec3(0.3, 0.59, 0.11);
		vec4 l = texture(colour_tex, uv - vec2(px.x, 0.0)), r = texture(colour_tex, uv + vec2(px.x, 0.0));
		vec4 t = texture(colour_tex, uv - vec2(0.0, px.y)), b = texture(colour_tex, uv + vec2(0.0, px.y));
		slope += vec2(dot(r.rgb - l.rgb, g), dot(b.rgb - t.rgb, g)) * detail * step(0.99, min(min(l.a, r.a), min(t.a, b.a)));
	}
	float facing = dot(slope, SUN) / sqrt(1.0 + dot(slope, slope));
	float light = gain * (1.0 - 0.58 * shadow) * (1.0 - 0.6 * closed) * (1.0 + slopes * clamp(facing, -1.0, 1.0));
	if (see_through) {
		// painted over nothing, colours come out multiplied by their alpha
		float dark = max(0.5 * shadow, 0.45 * closed);
		float a = c.a + (1.0 - c.a) * dark;
		COLOR = vec4(c.rgb * light / max(a, 0.004), a);
	} else {
		vec3 land_light = land_at.z > 0.0 ? hills(UV) : vec3(1.0);
		COLOR = vec4(c.rgb * light * land_light, 1.0);
	}
}
