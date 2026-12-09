// A sun shadow on the ground, cast from a baked height image (red = height, alpha = solid; see
// tools/sprites/bake.py save_height). The sun is fixed in the world, so as the owner turns, the
// shadow keeps falling the same way: each ground pixel looks back towards the sun and is shaded
// if something there stands tall enough to block it. The draw call's red = the height scale,
// green = how tall the tallest part is (/ 32 units): it looks no further back than that.
shader_type canvas_item;
render_mode unshaded;

uniform vec2 sun = vec2(0.65, 0.76);  // the way shadows fall, in the world (the old drop shadows' way)
uniform float slope = 1.1;            // shadow length per unit of height (a low, late-day sun)
uniform float strength = 0.55;
uniform float upp = 0.4;              // map units a pixel in the height images
uniform float height_max = 64.0;      // map units at full red

const float STEP = 1.5;  // units of height between samples (SunShadow.STEP)

varying vec2 step_local;
varying vec3 call_col;  // the draw call's red (height scale), green (tallest) and alpha, before the texture is mixed in

void vertex() {
	mat2 m = mat2(MODEL_MATRIX[0].xy, MODEL_MATRIX[1].xy);
	step_local = inverse(m) * sun * slope;  // in the image's own frame, however it's turned
	call_col = vec3(COLOR.r, COLOR.g, COLOR.a);
}

void fragment() {
	vec2 st = step_local * TEXTURE_PIXEL_SIZE / upp;  // uv per unit of height
	float hs = call_col.x * height_max;
	float sh = 0.0;
	// the samples start at a different height on each pixel, so their steps blur into a soft
	// edge instead of showing as stairs
	float j = fract(sin(dot(FRAGCOORD.xy, vec2(12.9898, 78.233))) * 43758.5453);
	int n = int(ceil(call_col.y * 32.0 / STEP));  // only as far as anything here stands tall
	for (int i = 0; i < 18; i++) {
		if (i >= n) break;
		float h = (float(i) + j) * STEP;  // up to 27 units tall (the Vigil's turret)
		vec4 t = texture(TEXTURE, UV - st * h);
		sh = max(sh, t.a * smoothstep(h - 2.0, h + 2.0, t.r * hs));
	}
	COLOR = vec4(0.0, 0.0, 0.0, sh * strength * call_col.z);
}
