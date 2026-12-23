shader_type canvas_item;
render_mode unshaded;
// The height of the ground as faint colours with contour lines, under the Cover view: blue in the lowest
// hollows, through green and yellow, to red on the tops.

uniform sampler2D land : filter_linear, repeat_disable;  // map units, one pixel a cell
uniform vec2 land_texel;
uniform float land_top = 1.0;
uniform float line_every = 8.8;  // map units between contour lines
uniform float strength = 0.27;

float z(vec2 p) {  // (a little smoothed, so the lines run in curves)
	vec2 t = land_texel * 0.5;
	return (texture(land, p + t).r + texture(land, p - t).r + texture(land, p + vec2(t.x, -t.y)).r + texture(land, p + vec2(-t.x, t.y)).r) * 0.25;
}

void fragment() {
	float h = z(UV) / line_every;
	float bands = land_top / line_every;
	float k = clamp((floor(h) + 0.5) / bands, 0.0, 1.0);
	vec3 c = mix(vec3(0.1, 0.25, 0.85), vec3(0.08, 0.6, 0.55), smoothstep(0.0, 0.3, k));
	c = mix(c, vec3(0.5, 0.72, 0.22), smoothstep(0.3, 0.52, k));
	c = mix(c, vec3(0.95, 0.72, 0.15), smoothstep(0.52, 0.75, k));
	c = mix(c, vec3(0.92, 0.2, 0.1), smoothstep(0.75, 1.0, k));
	float from_line = abs(fract(h - 0.5) - 0.5) / max(fwidth(h), 0.0001);
	float line = 1.0 - smoothstep(0.5, 1.4, from_line);
	COLOR = vec4(mix(c, c * 0.5 + 0.5, line), mix(strength, 0.65, line));
}
