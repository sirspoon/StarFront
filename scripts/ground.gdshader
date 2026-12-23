shader_type canvas_item;
render_mode unshaded;
// The bare ground under everything on the map: earth, with grass, gravel paths and tarmac where
// `cover` says (see MapView._make_cover). Where two meet, the one whose surface stands higher shows
// first, so edges are ragged. With `relief` on it draws the surface's height instead of its colour.
// The pictures are made by tools/make_ground.py (alpha = height).

uniform sampler2D cover : filter_linear_mipmap;  // red grass, green gravel, blue tarmac, one per cell and up
uniform sampler2D earth : filter_linear_mipmap, repeat_enable;
uniform sampler2D grass : filter_linear_mipmap, repeat_enable;
uniform sampler2D gravel : filter_linear_mipmap, repeat_enable;
uniform sampler2D asphalt : filter_linear_mipmap, repeat_enable;
uniform vec2 world_size;
uniform bool relief = false;
uniform float ground_height = 0.3;

varying vec2 world;

void vertex() {
	world = VERTEX;
}

// each picture twice, at two sizes and angles, one or the other showing by patches: the repeat is lost
vec4 surface(sampler2D t, vec2 p, float k) {
	vec4 a = texture(t, p / 256.0);
	vec4 b = texture(t, vec2(p.x * 0.83 + p.y * 0.56, -p.x * 0.56 + p.y * 0.83) / 301.0 + 0.37);
	return mix(a, b, smoothstep(0.42, 0.58, k + (b.a - a.a) * 0.3));
}

void fragment() {
	vec2 p = world;
	float broad = texture(earth, p / 1340.0 + 0.21).a;
	float patchy = texture(gravel, p.yx / 770.0).a;
	float wander = texture(earth, p / 190.0).a - 0.5;
	vec2 bend = vec2(wander, texture(earth, p.yx / 170.0 + 0.5).a - 0.5);
	vec4 e = surface(earth, p, broad);
	vec4 g = surface(grass, p, patchy);
	vec4 v = surface(gravel, p, broad);
	vec4 r = surface(asphalt, p, patchy);
	vec3 c = texture(cover, (p + bend * 9.0) / world_size).rgb;
	float road = texture(cover, (p + bend * 1.6) / world_size).b;
	vec3 wide = textureLod(cover, (p + bend * 20.0) / world_size, 3.5).rgb;

	vec4 s = e;
	s = mix(s, v, smoothstep(0.38, 0.62, c.g + (v.a - e.a) * 0.35 + wander * 0.5));
	s = mix(s, g, smoothstep(0.4, 0.6, c.r + (g.a - s.a) * 0.4 + wander * 0.7) * step(0.02, c.r));
	// dust and dirt blown in along the edges of the road
	float dirty = smoothstep(0.75, 0.35, wide.b + (patchy - 0.5) * 0.9);
	r.rgb = mix(r.rgb, e.rgb * 0.82, dirty * 0.62 * smoothstep(0.25, 0.7, e.a));
	s = mix(s, r, smoothstep(0.42, 0.58, road + (r.a - 0.5) * 0.2));
	if (relief) {
		COLOR = vec4(vec3(ground_height + (s.a - 0.55) * 0.05), 1.0);
	} else {
		COLOR = vec4(s.rgb * (0.72 + 0.56 * broad), 1.0);
	}
}
