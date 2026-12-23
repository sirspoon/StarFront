// A bright line round the edge of a soldier or vehicle, whatever its picture (see TroopOutline):
// the shape comes from its height image (alpha = solid), widened by a line's width and filled with
// the draw call's colour. The owner is drawn on top, so only the edge shows. Unshaded, so it stays
// just as clear on dark ground.
shader_type canvas_item;
render_mode unshaded;

uniform float upp = 0.4;         // map units a pixel in the height images (SunShadow.UPP)
uniform float screen_px = 1.7;   // the line's width on screen...
uniform float min_units = 0.9;   // ...but never thinner than this in map units (zoomed right in)
uniform float max_units = 3.5;   // ...or wider than this (zoomed right out; TroopOutline.REACH leaves room)

varying vec4 line_col;
varying vec2 spot;  // in map units, unlike UV even on a crawling man's bent grid

void vertex() {
	line_col = COLOR;
	spot = VERTEX;
}

void fragment() {
	float units = length(dFdx(spot));  // map units a screen pixel
	float width = clamp(screen_px * units, min_units, max_units);
	vec2 w = width / upp * TEXTURE_PIXEL_SIZE;
	float a = texture(TEXTURE, UV).a;
	// two rings of samples, the inner one so that thin barrels and blades leave no gaps
	for (int i = 0; i < 8; i++) {
		if (a > 0.95) break;
		float t = float(i) * 0.7853982;
		vec2 d = vec2(cos(t), sin(t)) * w;
		a = max(a, max(texture(TEXTURE, UV + d).a, texture(TEXTURE, UV + d * 0.5).a));
	}
	COLOR = vec4(line_col.rgb, line_col.a * smoothstep(0.25, 0.75, a));
}
