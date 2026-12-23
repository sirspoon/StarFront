class_name Crawl
extends RefCounted
## How a lying man crawls. His one baked lying-down picture is laid on a grid and bent: the legs are
## drawn up and pushed straight in turn, the elbow on the other side reaches forward with each, and
## his body sways a little over them. The same bent grid carries his sun shadow and his outline.
## Grids are shared by every man of the same build and kept, so a crawling man costs no more
## work a frame than any other. The feet move back under him as fast as he moves forward, so
## whichever is pushing stays where it is on the ground.

const STEPS := 12      # pictures in a full crawl (both legs)
const LEVELS := 5      # how far into the movement he is: easing in and out of it as he starts and stops
const EDGE := 10.0     # map units of grid round the picture, for the shadow and the outline

const RISE_STEPS := 8  # pictures in gathering himself to get up (see rise_mesh)

enum Layer { BODY, HEIGHT }

static var _builds := {}


## Where his joints are in the lying-down picture (tools/sprites/infantry.py: sworn_soldier and
## legion_soldier, `prone`), and how far he moves. Index 0 is his left side, 1 his right.
class Build:
	var id := ""
	var rect := Rect2()
	var hip: Array[Vector2]
	var knee: Array[Vector2]
	var ankle: Array[Vector2]
	var elbow: Array[Vector2]
	var reach: Array[float]  # how far each elbow reaches either way
	var arm := 6.0           # how much of him moves with an elbow
	var stride := 7.0        # how far a foot is drawn up
	var bend := 3.0          # half the length of a knee's or hip's bend
	var verts := PackedVector2Array()
	var index := PackedInt32Array()
	var body_index := PackedInt32Array()
	var uvs := {}
	var meshes := {}  # step -> its grids
	# getting up: where his joints are once his knees are drawn up beside him, and how his chest and arms
	# move back a little with them ([from x, to x] along him; past the last, it just shifts)
	var rise_hip: Array[Vector2]
	var rise_knee: Array[Vector2]
	var rise_ankle: Array[Vector2]
	var rise_front: Array[Vector2]
	var rise_meshes: Array = []


static func build_for(s: Soldier) -> Build:
	if s.crawl_build == null or s.crawl_build_heavy != s.heavy:  # (a loader can take the gun over)
		s.crawl_build = _find_build(s)
		s.crawl_build_heavy = s.heavy
	return s.crawl_build


static func _find_build(s: Soldier) -> Build:
	var rigid: bool = s.heavy or s.mortar or s.kind == "lancer"  # a long weapon over his right shoulder mustn't bend
	var caped: bool = s.kind == "champion" or s.kind == "blade_champion" or s.kind == "oathblade"
	var k: float = {"pyre_warden": 1.14, "bastion": 1.18}.get(s.kind, 1.0)
	var id := "%s|%s|%s|%s" % [s.faction, k, rigid, caped]
	if _builds.has(id):
		return _builds[id]
	var b := Build.new()
	b.id = id
	b.rect = s.sprite_rect(Soldier.sprite_tex(s.prone_name()), true)
	if s.faction == "sworn":
		b.hip = [Vector2(-9.0, -3.1) * k, Vector2(-8.8, 3.2) * k]
		b.knee = [Vector2(-19.6, -4.8) * k, Vector2(-17.8, 7.4) * k]
		b.ankle = [Vector2(-29.0, -5.8) * k, Vector2(-27.0, 6.7) * k]
		b.elbow = [Vector2(17.0, -6.5) * k, Vector2(16.0, 9.5) * k]
		b.rise_hip = [Vector2(-8.5, -3.1) * k, Vector2(-8.5, 3.2) * k]
		b.rise_knee = [Vector2(-4.0, -10.0) * k, Vector2(-9.5, 8.5) * k]
		b.rise_ankle = [Vector2(-13.5, -8.5) * k, Vector2(-18.5, 7.5) * k]
		b.rise_front = [Vector2(-9.0, -8.5) * k, Vector2(8.6, 7.6) * k, Vector2(20.0, 16.0) * k]
		b.reach = [2.6 * k, 0.0 if rigid else 2.2 * k]
		b.stride = (5.0 if caped else 6.2) * k  # (a cape goes with his legs: not too far)
		b.arm = 6.0 * k
		b.bend = 3.0 * k
	else:
		b.hip = [Vector2(-6.0, -2.2), Vector2(-6.0, 2.2)]
		b.knee = [Vector2(-14.4, -3.6), Vector2(-12.8, 5.2)]
		b.ankle = [Vector2(-21.8, -4.4), Vector2(-20.0, 4.6)]
		b.elbow = [Vector2(13.0, -5.5), Vector2(10.8, 7.5)]
		b.rise_hip = [Vector2(-5.8, -2.2), Vector2(-5.8, 2.2)]
		b.rise_knee = [Vector2(-3.0, -7.5), Vector2(-6.5, 6.4)]
		b.rise_ankle = [Vector2(-9.8, -6.4), Vector2(-13.3, 5.6)]
		b.rise_front = [Vector2(-6.0, -5.8), Vector2(7.0, 6.2), Vector2(16.0, 13.6)]
		b.reach = [2.0, 0.0 if rigid else 1.7]
		b.stride = 4.9
		b.arm = 4.6
		b.bend = 2.4
	_make_grid(b)
	_builds[id] = b
	return b


## The grid at rest: fine over his legs and arms, with one long cell all round (the shadow's and the
## outline's room) and over the empty end of the picture.
static func _make_grid(b: Build) -> void:
	var r := b.rect.grow(EDGE)
	var cell := b.bend
	var xs: Array[float] = [r.position.x]
	var x := b.rect.position.x
	while x < b.elbow[0].x + b.arm * 2.0:
		xs.append(x)
		x += cell
	xs.append(x)
	xs.append(maxf(r.end.x, x + cell))
	var ys: Array[float] = [r.position.y]
	var half := ceili(b.rect.end.y / cell)
	for j in range(-half, half + 1):
		ys.append(j * cell)
	ys.append(r.end.y)
	var rows := ys.size()
	for vx in xs:
		for j in rows:
			b.verts.append(Vector2(vx, ys[j]))
	for i in xs.size() - 1:
		for j in rows - 1:
			var a := i * rows + j
			var cell_index := PackedInt32Array([a, a + rows, a + 1, a + 1, a + rows, a + rows + 1])
			b.index.append_array(cell_index)
			if i > 0 and j > 0 and j < rows - 2:  # (his picture doesn't reach into the edge)
				b.body_index.append_array(cell_index)
	var body := PackedVector2Array()
	var height := PackedVector2Array()
	var padded := b.rect.grow(SunShadow.PAD)
	for v in b.verts:
		body.append((v - b.rect.position) / b.rect.size)
		height.append((v - padded.position) / padded.size)
	b.uvs = {Layer.BODY: body, Layer.HEIGHT: height}


## Which step of the crawl he's at after going `walk` (Soldier.walk: 4 map units to 1).
static func step_at(b: Build, walk: float) -> int:
	return posmod(int(walk * 4.0 / (b.stride * 2.0) * STEPS), STEPS)


## The bones' places at a step: for each leg its turned thigh and shin, for each arm its reach.
static func _pose(b: Build, step: int) -> Dictionary:
	var ph := TAU * step / STEPS
	var p := {"sway": sin(ph) * 0.06, "thigh": [], "shin": [], "reach": []}
	for i in 2:
		var side := -1.0 if i == 0 else 1.0
		var up := 0.5 + 0.5 * sin(ph) * side  # 1: this leg fully drawn up
		var h := b.hip[i]
		var l1 := h.distance_to(b.knee[i])
		var l2 := b.knee[i].distance_to(b.ankle[i])
		var foot := b.ankle[i] + Vector2(b.stride * up, side * up)
		var to := foot - h
		var d := clampf(to.length(), absf(l1 - l2) + 0.1, l1 + l2 - 0.01)
		var along := (l1 * l1 - l2 * l2 + d * d) / (2.0 * d)
		var dir := to.normalized()
		var out := dir.orthogonal()
		if out.y * side < 0.0:
			out = -out
		var kn := h + dir * along + out * sqrt(maxf(l1 * l1 - along * along, 0.0))
		foot = h + dir * d
		p.thigh.append(Transform2D((kn - h).angle() - (b.knee[i] - h).angle(), h) * Transform2D(0.0, -h))
		p.shin.append(Transform2D((foot - kn).angle() - (b.ankle[i] - b.knee[i]).angle(), kn) * Transform2D(0.0, -b.knee[i]))
		p.reach.append(-sin(ph) * side * b.reach[i])  # the elbow across from the leg goes with it
	return p


## Where a point of the lying-down picture goes.
static func _bend(b: Build, p: Dictionary, v: Vector2) -> Vector2:
	if v.x < b.hip[0].x + b.bend:
		var res: Array[Vector2] = [v, v]
		for i in 2:
			var knee_w := smoothstep(b.knee[i].x + b.bend, b.knee[i].x - b.bend, v.x)
			var hip_w := smoothstep(b.hip[i].x + b.bend, b.hip[i].x - b.bend, v.x)
			var leg: Vector2 = (p.thigh[i] * v).lerp(p.shin[i] * v, knee_w)
			res[i] = v.lerp(leg, hip_w)
		return res[0].lerp(res[1], smoothstep(-b.bend * 0.7, b.bend * 0.7, v.y))
	var q := v
	for i in 2:
		var d := (v - b.elbow[i]) / b.arm
		q.x += p.reach[i] * exp(-d.length_squared())
	var mid := Vector2(b.hip[0].x + b.bend, 0.0)
	return mid + (q - mid).rotated(p.sway * smoothstep(0.0, b.bend * 3.0, v.x - mid.x))


## Turns and stretches a bone from a-b to c-d.
static func _bone(a: Vector2, b: Vector2, c: Vector2, d: Vector2) -> Transform2D:
	return Transform2D((d - c).angle(), Vector2(c.distance_to(d) / a.distance_to(b), 1.0), 0.0, c) \
			* Transform2D(-(b - a).angle(), Vector2.ZERO) * Transform2D(0.0, -a)


## Where a point goes along him as he draws his elbows in under him. His back stays as long as it
## was: it's still level, and squeezing the picture there looks like squashing him.
static func _rise_front(b: Build, v: Vector2, up: float) -> Vector2:
	var f := b.rise_front
	var x: float = f[2].y + v.x - f[2].x
	for i in 2:
		if v.x < f[i + 1].x:
			x = remap(v.x, f[i].x, f[i + 1].x, f[i].y, f[i + 1].y)
			break
	return Vector2(lerpf(v.x, x, up), v.y)


## The lying-down picture's grid as he gathers himself to get up, `g` of the way (0 to 1): his knees
## come up beside him and he pushes back onto them. (His "rise" picture takes over from there.)
static func _rise_points(b: Build, g: float) -> PackedVector2Array:
	var legs := smoothstep(0.0, 0.85, g)
	var chest := smoothstep(0.15, 1.0, g)
	var thigh: Array[Transform2D] = []
	var shin: Array[Transform2D] = []
	for i in 2:
		var h := b.hip[i].lerp(b.rise_hip[i], chest)
		var t0 := b.knee[i] - b.hip[i]
		var t1 := b.rise_knee[i] - b.rise_hip[i]
		var kn := h + Vector2.from_angle(lerp_angle(t0.angle(), t1.angle(), legs)) * lerpf(t0.length(), t1.length(), legs)
		var s0 := b.ankle[i] - b.knee[i]
		var s1 := b.rise_ankle[i] - b.rise_knee[i]
		var an := kn + Vector2.from_angle(lerp_angle(s0.angle(), s1.angle(), legs)) * lerpf(s0.length(), s1.length(), legs)
		thigh.append(_bone(b.hip[i], b.knee[i], h, kn))
		shin.append(_bone(b.knee[i], b.ankle[i], kn, an))
	var pts := PackedVector2Array()
	for v in b.verts:
		var q := _rise_front(b, v, chest)
		if v.x < b.hip[0].x + b.bend:
			var res: Array[Vector2] = [q, q]
			for i in 2:
				var leg := (thigh[i] * v).lerp(shin[i] * v, smoothstep(b.knee[i].x + b.bend, b.knee[i].x - b.bend, v.x))
				res[i] = q.lerp(leg, smoothstep(b.hip[i].x + b.bend, b.hip[i].x - b.bend, v.x))
			q = res[0].lerp(res[1], smoothstep(-b.bend * 0.7, b.bend * 0.7, v.y))
		pts.append(q)
	return pts


## His bent grid as he gets up from the ground, `g` (0 to 1) of the way to having his knees drawn up.
static func rise_mesh(b: Build, g: float, layer: Layer) -> ArrayMesh:
	if b.rise_meshes.is_empty():
		b.rise_meshes.resize(RISE_STEPS)
	var i := clampi(ceili(g * RISE_STEPS) - 1, 0, RISE_STEPS - 1)
	if b.rise_meshes[i] == null:
		b.rise_meshes[i] = _mesh_pair(b, _rise_points(b, float(i + 1) / RISE_STEPS))
	return b.rise_meshes[i][layer]


## Something the game draws on him itself (a blade in his hand, a pilot light): where it goes.
static func point(s: Soldier, v: Vector2) -> Vector2:
	var b := build_for(s)
	if s.crawl_level() == 0:
		return _rise_front(b, v, smoothstep(0.15, 1.0, s.gather())) if s.is_rising() else v
	return v.lerp(_bend(b, _pose(b, step_at(b, s.walk)), v), float(s.crawl_level()) / LEVELS)


## His bent grid, for his picture (BODY) or his height image (HEIGHT: shadow, outline).
static func mesh_for(b: Build, step: int, level: int, layer: Layer) -> ArrayMesh:
	if not b.meshes.has(step):
		b.meshes[step] = _make_meshes(b, step)
	return b.meshes[step][level - 1][layer]


## The grids of one step: for each level, his picture's and his height image's.
static func _make_meshes(b: Build, step: int) -> Array:
	var pose := _pose(b, step)
	var full := PackedVector2Array()
	for v in b.verts:
		full.append(_bend(b, pose, v))
	var made := []
	for level in range(1, LEVELS + 1):
		var pts := PackedVector2Array()
		pts.resize(b.verts.size())
		for i in pts.size():
			pts[i] = b.verts[i].lerp(full[i], float(level) / LEVELS)
		made.append(_mesh_pair(b, pts))
	return made


## A bent grid's points as two meshes: for his picture and for his height image.
static func _mesh_pair(b: Build, pts: PackedVector2Array) -> Array:
	var pair := []
	for l in [Layer.BODY, Layer.HEIGHT]:
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = pts
		a[Mesh.ARRAY_TEX_UV] = b.uvs[l]
		a[Mesh.ARRAY_INDEX] = b.body_index if l == Layer.BODY else b.index
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		pair.append(m)
	return pair


## Makes the grids these men will need at the start of a battle, one a frame, not all at once when
## they first go down.
static func warm_up(men: Array) -> void:
	var builds := {}
	for s in men:
		if not s.is_vehicle and s.body_sprite() != null and Soldier.sprite_tex(s.prone_name()) != null:
			builds[build_for(s)] = true
	var names := {}
	for s in men:
		if not s.is_vehicle and s.body_sprite() != null:
			names[s.prone_name().replace("_prone", "_rise")] = true
	for n in names:  # (the picture used only while getting up)
		Soldier.sprite_tex(n)
		SunShadow.height_tex(n)
		await Engine.get_main_loop().process_frame
	for b in builds:
		for step in STEPS:
			mesh_for(b, step, 1, Layer.BODY)
			await Engine.get_main_loop().process_frame
		for i in RISE_STEPS:
			rise_mesh(b, float(i + 1) / RISE_STEPS, Layer.BODY)
			await Engine.get_main_loop().process_frame
