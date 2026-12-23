// The cold crust of a molten scar (see support.gd, Scars): the strip as painted, with its two ends
// rounded off raggedly. Each quad's colour carries its own numbers: g = where on the strip it
// starts, b = how much of the strip it covers (both in strip lengths).
shader_type canvas_item;

uniform sampler2D heat_tex : repeat_enable, filter_linear_mipmap;

varying vec4 scar;

void vertex() {
	scar = COLOR;
	COLOR = vec4(1.0);
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float at = (UV.x - scar.g) * 16.0;  // along it, in half-widths; the end rods landed 2 in from the quad's ends
	float past = max(max(2.0 - at, at - (scar.b * 16.0 - 2.0)), 0.0);
	float across = abs(UV.y - 0.5) * 4.0;
	past /= sqrt(max(0.05, 1.0 - across * across * 0.25));
	past *= 0.6 + 0.8 * texture(heat_tex, UV).b;
	c.a *= 1.0 - smoothstep(0.55, 1.3, past);
	COLOR = c;
}
