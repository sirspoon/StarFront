class_name Roofs
extends Node2D
## The buildings' roofs, drawn over everything inside them. A building's roof fades
## away while any of the player's soldiers is inside it or just outside it, so the
## player can see in. Roofs are repainted when shells break them or walls fall.
## Each roof is a lot of small shapes (thousands of draw calls over a whole town), so
## once the map is ready each is painted into an image of its own in one set of off-screen
## viewports (made then and reused, see MapView's patch kit) and shown as one picture;
## until then, and with no screen or the plain map, the shapes are drawn directly. Like the map's
## tiles, a roof is painted twice, its colours and its heights, and map_compose.gdshader puts
## the two together with shadows (past its edges too: they fall on the ground below).

const C := BattleMap.CELL

var main: Node
var map: BattleMap
var nodes: Array = []      # one Node2D per building: its RoofPiece until baked, then a Sprite2D
var pieces: Array = []     # the live RoofPiece of each building (null once baked)
var bake_queue: Array = [] # buildings waiting to be painted into images
var waiting := {}          # building -> [first, latest] hit (ms): damaged, to be painted again shortly
var baking := false
var kit := {}              # the viewports roofs are painted in: paint, heights, and final, the two put together
const MARGIN_LT := 32.0    # px of room round a roof for what overhangs it: signs, and the
const MARGIN_RB := 120.0   # long shadows of the spire and smokestacks (thrown down-right)
var alpha: Array = []      # current opacity of each roof
var check_timer := 0.0


func setup(m: Node) -> void:
	main = m
	map = m.map
	z_index = 3  # above soldiers and wrecks, below smoke, fire and shots
	for i in map.buildings.size():
		var view := Node2D.new()
		view.light_mask = 2
		add_child(view)
		var piece := RoofPiece.new()
		piece.roofs = self
		piece.index = i
		piece.light_mask = 2  # only the moon lights roofs: no wall shadows or fire glow cut into blocks
		view.add_child(piece)
		nodes.append(view)
		pieces.append(piece)
		alpha.append(1.0)
	map.roof_changed.connect(_on_roof_changed)
	if not Settings.is_phone():
		# smoke from working chimneys: the works and taverns, and now and then a home
		for i in map.buildings.size():
			var kind: String = map.building_kind[i] if i < map.building_kind.size() else ""
			if kind != "industry" and kind != "tavern" and not (kind == "home" and _hh(i, 1) < 0.35):
				continue
			for p in chimneys(i):
				var sm := SimpleParticles.new()
				sm.texture = main._dot_tex if main._dot_tex != null else main._soft_dot(64)
				sm.position = p
				sm.amount = 10
				sm.lifetime = 5.0
				sm.preprocess = 5.0
				sm.emission_radius = 2.0
				sm.direction = Vector2(0.6, -1)
				sm.spread = 15.0
				sm.gravity = Vector2(6, -4)
				sm.velocity_min = 5.0
				sm.velocity_max = 10.0
				sm.scale_min = 0.25
				sm.scale_max = 0.45
				var curve := Curve.new()
				curve.add_point(Vector2(0, 0.4))
				curve.add_point(Vector2(1, 2.0))
				sm.scale_curve = curve
				sm.color_ramp = main._ramp([Color(0.3, 0.29, 0.28, 0.0), Color(0.32, 0.31, 0.3, 0.35), Color(0.4, 0.39, 0.38, 0.0)])
				sm.z_index = 5
				sm.emitting = true
				main.add_child(sm)


## Chimney stacks on building i's roof: two big ones on the works, one on taverns and on
## some homes. Picked from the map seed, so they're the same every time.
func chimneys(i: int) -> Array:
	var r: Rect2i = map.buildings[i]
	var kind: String = map.building_kind[i] if i < map.building_kind.size() else ""
	var n := 2 if kind == "industry" else (1 if kind == "tavern" or (kind == "home" and _hh(i, 0) < 0.6) else 0)
	var out: Array = []
	for k in n:
		var c := Vector2i(r.position.x + 1 + int(_hh(i, 10 + k) * maxi(1, r.size.x - 2)), r.position.y + 1 + int(_hh(i, 20 + k) * maxi(1, r.size.y - 2)))
		out.append(Vector2(c) * C + Vector2(C, C) * 0.5)
	return out


func _hh(a: int, b: int) -> float:
	return float(hash(Vector3i(a, b, map.map_seed + 77)) % 10000) / 10000.0


## Is any of the player's soldiers in or right beside building i?
func player_near(i: int) -> bool:
	var r: Rect2i = map.buildings[i]
	var area := Rect2(Vector2(r.position * C), Vector2(r.size * C)).grow(C * 2.0)
	for s in main.soldiers:
		if s.team == main.player_team and s.is_alive() and area.has_point(s.position):
			return true
	return false


var textured := false


func _on_roof_changed(b: int) -> void:
	if pieces[b] != null:
		pieces[b].queue_redraw()
	else:
		# a burst of blasts repaints it once, when they stop (or every second and a half, if they don't)
		var now := Time.get_ticks_msec()
		if not waiting.has(b):
			waiting[b] = [now, now]
		waiting[b][1] = now


## Whether roofs get painted into images (not without a screen, or with the plain map).
func _can_bake() -> bool:
	return main.map_view.enabled and Settings.on("bake", true) and not "--live-roofs" in OS.get_cmdline_user_args()


func _make_kit() -> void:
	var biggest := Vector2.ZERO
	for r: Rect2i in map.buildings:
		biggest = biggest.max(Vector2(r.size * C) + Vector2(MARGIN_LT + MARGIN_RB, MARGIN_LT + MARGIN_RB))
	var sc: float = main.map_view.SCALE
	var size := Vector2i((biggest * sc).ceil())
	for what in ["paint", "heights", "final"]:
		var vp := SubViewport.new()
		vp.size = size
		vp.transparent_bg = what != "heights"
		vp.disable_3d = true
		vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
		vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		add_child(vp)
		kit[what] = vp
		if what == "final":
			var mat := ShaderMaterial.new()
			mat.shader = preload("res://scripts/map_compose.gdshader")
			mat.set_shader_parameter("colour_tex", kit.paint.get_texture())
			mat.set_shader_parameter("height_tex", kit.heights.get_texture())
			mat.set_shader_parameter("unit", Vector2(sc, sc) / Vector2(size))
			mat.set_shader_parameter("per_unit", MapPainter.PER_UNIT)
			mat.set_shader_parameter("see_through", true)
			mat.set_shader_parameter("detail", 2.2)
			var all := ColorRect.new()
			all.size = Vector2(size)
			all.material = mat
			vp.add_child(all)
			continue
		if what == "heights":  # what lies round and below the roof: far down
			var below := ColorRect.new()
			below.color = Color.BLACK
			below.size = Vector2(size)
			vp.add_child(below)
		var holder := Node2D.new()
		holder.name = "Holder"
		holder.scale = Vector2(sc, sc)
		vp.add_child(holder)


func _bake_next() -> void:
	baking = true
	await _bake(bake_queue.pop_front())
	baking = false


static func _trim(job: Dictionary) -> void:
	job.used = job.img.get_used_rect()
	if job.used.size.x > 0 and job.used.size.y > 0:
		job.img = job.img.get_region(job.used)
		job.img.generate_mipmaps()


## Paints building b's roof into an image and shows that instead of the shapes.
func _bake(b: int) -> void:
	var r: Rect2i = map.buildings[b]
	var sc: float = main.map_view.SCALE
	var origin := Vector2(r.position * C) - Vector2(MARGIN_LT, MARGIN_LT)
	var painters: Array = []
	for what in ["paint", "heights"]:
		var painter := RoofPiece.new()
		painter.roofs = self
		painter.index = b
		painter.relief = what == "heights"
		var holder: Node2D = kit[what].get_node("Holder")
		holder.position = -origin * sc
		holder.add_child(painter)
		painters.append(painter)
		kit[what].render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	if not is_instance_valid(kit.final):
		return  # the battle was left mid-bake
	kit.final.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	if not is_instance_valid(kit.final):
		return
	var img: Image = kit.final.get_texture().get_image()
	for painter in painters:
		painter.queue_free()
	# trim it to what was drawn and make its mipmaps on another thread: it's a big image
	var job := {"img": img, "used": Rect2i()}
	var task := WorkerThreadPool.add_task(_trim.bind(job))
	while not WorkerThreadPool.is_task_completed(task):
		await get_tree().process_frame
	WorkerThreadPool.wait_for_task_completion(task)
	img = job.img
	var used: Rect2i = job.used
	var view: Node2D = nodes[b]
	for ch in view.get_children():
		ch.queue_free()
	pieces[b] = null
	if used.size.x <= 0 or used.size.y <= 0:
		return  # nothing left of this roof
	var spr := Sprite2D.new()
	spr.centered = false
	spr.texture = ImageTexture.create_from_image(img)
	spr.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	spr.light_mask = 2
	spr.scale = Vector2(1.0 / sc, 1.0 / sc)
	spr.position = origin + Vector2(used.position) / sc
	view.add_child(spr)


func _process(dt: float) -> void:
	if not textured and main.map_view.ready_drawn:
		textured = true  # the ground textures are ready: repaint with them (into images, where we can)
		if _can_bake():
			_make_kit()
			bake_queue = range(nodes.size())
		else:
			for pc in pieces:
				pc.queue_redraw()
	for b in waiting.keys():
		var now := Time.get_ticks_msec()
		if now - waiting[b][1] > 250 or now - waiting[b][0] > 1500:
			waiting.erase(b)
			if not bake_queue.has(b):
				bake_queue.append(b)
	if not baking and not bake_queue.is_empty() and not kit.is_empty():
		_bake_next()
	check_timer -= dt
	if check_timer <= 0.0:
		check_timer = 0.2
		for i in nodes.size():
			nodes[i].set_meta("open", player_near(i))
	for i in nodes.size():
		var target := 0.0 if nodes[i].get_meta("open", false) else 1.0
		alpha[i] = move_toward(alpha[i], target, dt * 3.0)
		nodes[i].modulate.a = alpha[i]
		nodes[i].visible = alpha[i] > 0.01


## Whether a roof hides point p (used to mark spotted enemies under one).
func hides(p: Vector2) -> bool:
	var c := map.cell_of(p)
	if not map.in_bounds(c) or map.roof_at(c) <= 0.0:
		return false
	var b := map.building_of[c.y * BattleMap.W + c.x]
	return b >= 0 and alpha[b] > 0.5


class RoofPiece:
	extends Node2D
	## One building's roof. With `relief` on it paints how high everything stands instead of its colours
	## (see HeightPainter), so the two can be put together with shadows and shading.
	var roofs: Roofs
	var index := 0
	var relief := false

	const HOLE := Color(0.05, 0.045, 0.04, 0.92)
	const EAVE := 1.0   # heights: the edge of a roof, and how much a ridge rises above it
	const RISE := 5.0

	func _h(a: int, b: int, k: int) -> float:
		return float(hash(Vector3i(a, b, k + roofs.map.map_seed)) % 10000) / 10000.0

	func _z(z: float) -> Color:
		var v := MapPainter.height(z)
		return Color(v, v, v)

	## A thing from the scenery sheet.
	func _put(what: String, at: Vector2, turn := 0.0, grow := Vector2.ONE, tint := Color.WHITE) -> void:
		MapPainter.lay(self, what, at, turn, grow, Color(1, 1, 1, tint.a) if relief else tint, "scenery_h" if relief else "scenery")

	func _block(r: Rect2, col: Color, z: float) -> void:
		draw_rect(r, _z(z) if relief else col)

	## A soft stain, kept small enough to stay on the roof (off its edges and holes).
	func _stain(p: Vector2, r: float, col: Color, seed_v: int, has: Callable) -> void:
		if relief:
			return
		while r > 3.0:
			var fits := true
			for k in 8:
				if not has.call(roofs.map.cell_of(p + Vector2.from_angle(k * TAU / 8.0) * r)):
					fits = false
					break
			if fits:
				_put("smudge%d" % (seed_v % 3), p, seed_v * 1.7, Vector2.ONE * r / 14.0, col)
				return
			r *= 0.7

	## The shadow of something far taller than the roof: long, and fading as it goes.
	func _long_shadow(at: Vector2, half: float, tip: float, throw: Vector2) -> void:
		if relief:
			return
		var side := throw.normalized().orthogonal()
		var near := Color(0, 0, 0, 0.42)
		var far := Color(0, 0, 0, 0.16)
		draw_polygon(PackedVector2Array([at + side * half, at - side * half, at + throw - side * tip, at + throw + side * tip]), PackedColorArray([near, near, far, far]))

	## A broken roof edge from a to b, the hole lying in direction d: the edge wanders,
	## biting into the roof here (dark, the torn slates' shadow) and leaving broken slates
	## hanging out over the hole there. The ends depend only on the corner they sit on,
	## so the edges of neighbouring cells join up.
	func _ragged_edge(a: Vector2, b: Vector2, d: Vector2i, x: int, y: int, col: Color, z: float) -> void:
		var hole := _z(-6.0) if relief else HOLE
		if relief:
			col = _z(z)
		var inward := -Vector2(d)
		var n := 8
		# the depth at each end belongs to the corner it sits on (a wide, slow wander shared
		# with the next cell), plus a smaller bump in between and a little splintering
		var e0 := (_h(int(a.x), int(a.y), 200 + d.x * 2 + d.y) - 0.4) * 14.0
		var e1 := (_h(int(b.x), int(b.y), 200 + d.x * 2 + d.y) - 0.4) * 14.0
		var bump := (_h(x, y, 205 + d.x * 2 + d.y) - 0.5) * 8.0
		var base := PackedVector2Array()
		var prof := PackedVector2Array()
		var depth := PackedFloat32Array()
		for k in n + 1:
			var t := float(k) / n
			var p := a.lerp(b, t)
			var dep := lerpf(e0, e1, smoothstep(0.0, 1.0, t)) + bump * sin(t * PI)
			if k > 0 and k < n:
				dep += (_h(x * 9 + k, y, 210 + d.x * 2 + d.y) - 0.5) * 3.0
			base.append(p)
			depth.append(dep)
			prof.append(p + inward * dep)
		var none := PackedVector2Array()
		for k in n:
			var b0 := base[k]
			var b1 := base[k + 1]
			var c0 := hole if depth[k] > 0.0 else col
			var c1 := hole if depth[k + 1] > 0.0 else col
			if (depth[k] > 0.0) == (depth[k + 1] > 0.0):
				draw_primitive(PackedVector2Array([b0, prof[k], prof[k + 1], b1]), PackedColorArray([c0, c0, c0, c0]), none)
			else:  # the edge crosses the cell's border: split where it does
				var m := b0.lerp(b1, depth[k] / (depth[k] - depth[k + 1]))
				draw_primitive(PackedVector2Array([b0, prof[k], m]), PackedColorArray([c0, c0, c0]), none)
				draw_primitive(PackedVector2Array([m, prof[k + 1], b1]), PackedColorArray([c1, c1, c1]), none)
		if not relief:
			draw_polyline(prof, col.darkened(0.5), 0.8)  # the torn edge
		# a rafter sometimes sticks out into the hole
		if _h(x, y, 40 + d.x + d.y * 3) < 0.4:
			var t := 0.3 + _h(x, y, 45 + d.x) * 0.4
			var m := a.lerp(b, t) + inward * lerpf(e0, e1, t)
			draw_line(m + inward * 3.0, m + Vector2(d) * (4.0 + _h(x, y, 47 + d.y) * 6.0), _z(z - 1.0) if relief else Color(0.19, 0.145, 0.1), 1.6)

	func _draw() -> void:
		texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
		var map: BattleMap = roofs.map
		var r: Rect2i = map.buildings[index]
		var horiz := r.size.x >= r.size.y  # the ridge runs along the longer side
		var ridge := (r.position.y + r.size.y * 0.5) * C if horiz else (r.position.x + r.size.x * 0.5) * C
		var half := (r.size.y if horiz else r.size.x) * C * 0.5
		var is_chapel := map.chapel.encloses(r)
		var kind: String = map.building_kind[index] if index < map.building_kind.size() else "home"
		var flat := kind == "shop" or kind == "office" or kind == "bunker"  # flat roofs: tarred felt or concrete
		var made_of := "roof_slate"
		var tone := Color(0.2, 0.196, 0.19)
		match kind:
			"tavern":
				made_of = "roof_clay"
				tone = Color(0.235, 0.165, 0.137)
			"shop", "office":
				made_of = "roof_felt"
				tone = Color(0.185, 0.182, 0.178) if kind == "shop" else Color(0.235, 0.228, 0.215)
			"bunker":
				made_of = "ground_grain"
				tone = Color(0.29, 0.288, 0.26)
			"industry", "warehouse", "factorium", "factorium_wing":
				made_of = "roof_iron"
				tone = Color(0.27, 0.262, 0.25) if kind == "industry" or kind == "warehouse" else Color(0.235, 0.228, 0.22)
			_:
				if is_chapel:
					made_of = "roof_lead"
					tone = Color(0.215, 0.212, 0.203)
				elif _h(index, 0, 2) < 0.3:  # some homes are tiled in clay, browner than the taverns
					made_of = "roof_clay"
					tone = Color(0.235, 0.18, 0.15)
		tone = tone.lightened((_h(index, 0, 1) - 0.5) * 0.08)
		var tex := MapPainter.art(made_of)
		var paint := Color(tone.r / 0.74, tone.g / 0.74, tone.b / 0.74) if kind != "bunker" else Color.WHITE
		var shift := Vector2(_h(index, 3, 1), _h(index, 4, 1)).snapped(Vector2(1.0 / 32, 1.0 / 32))
		var has := func(c: Vector2i) -> bool: return map.in_bounds(c) and map.roof_at(c) > 0.0 and r.has_point(c)
		var up := func(p: Vector2) -> float:  # how high the roof is at p
			return EAVE if flat else EAVE + RISE * (1.0 - absf((p.y if horiz else p.x) - ridge) / half)
		var covered: Array[Vector2i] = []
		for x in range(r.position.x, r.end.x):
			for y in range(r.position.y, r.end.y):
				if has.call(Vector2i(x, y)):
					covered.append(Vector2i(x, y))
		# the covering, laid down the slope on each side of the ridge
		for c in covered:
			var o := Vector2(c) * C
			var parts := [Rect2(o, Vector2(C, C))]
			if not flat:  # a cell the ridge runs through is half one side, half the other
				var cut := ridge - (o.y if horiz else o.x)
				if cut > 0.1 and cut < C - 0.1:
					parts = [Rect2(o, Vector2(C, cut)), Rect2(o + Vector2(0, cut), Vector2(C, C - cut))] if horiz \
							else [Rect2(o, Vector2(cut, C)), Rect2(o + Vector2(cut, 0), Vector2(C - cut, C))]
			for part: Rect2 in parts:
				var pts := PackedVector2Array([part.position, Vector2(part.end.x, part.position.y), part.end, Vector2(part.position.x, part.end.y)])
				if relief:
					var cols := PackedColorArray()
					for p in pts:
						cols.append(_z(up.call(p)))
					draw_polygon(pts, cols)
					continue
				var uvs := PackedVector2Array()
				for p in pts:
					var q := p if flat else (Vector2(p.x, absf(p.y - ridge)) if horiz else Vector2(p.y, absf(p.x - ridge)))
					var far_side := not flat and (part.get_center().y if horiz else part.get_center().x) > ridge
					uvs.append(q / (128.0 if kind != "bunker" else 256.0) + shift + (Vector2(13.0 / 32, 0) if far_side else Vector2.ZERO))
				if kind == "bunker":
					draw_colored_polygon(pts, tone)
				draw_colored_polygon(pts, paint, uvs, tex)
		# weather: soot and damp in big soft patches, moss on the old slates
		for c in covered:
			var x := c.x
			var y := c.y
			if _h(x, y, 3) < 0.16:
				var moss := made_of != "roof_iron" and _h(x, y, 6) < 0.4
				_stain(Vector2(c) * C + Vector2(_h(x, y, 4), _h(x, y, 5)) * C, 8.0 + _h(x, y, 7) * 22.0,
						Color(0.15, 0.165, 0.1, 0.4) if moss else Color(0.04, 0.036, 0.032, 0.42), x * 7 + y, has)
			if made_of == "roof_iron" and _h(x, y, 9) < 0.09:
				_stain(Vector2(c) * C + Vector2(_h(x, y, 14), _h(x, y, 15)) * C, 12.0 + _h(x, y, 17) * 26.0, Color(0.2, 0.105, 0.06, 0.42), x * 5 + y, has)
		for c in covered:
			var o := Vector2(c) * C
			if not flat and absf((o.y if horiz else o.x) + C * 0.5 - ridge) < C * 0.5 + 0.1:
				if (o.y if horiz else o.x) + C * 0.5 > ridge + 0.1 and has.call(c - (Vector2i(0, 1) if horiz else Vector2i(1, 0))):
					pass  # (the cell on the other side of the ridge draws it)
				else:
					for k in 4:  # the ridge: capping tiles, end to end
						var shade := tone.lightened(0.05).darkened(_h(c.x * 4 + k, c.y * 4 + k, 8) * 0.2)
						var cap := Rect2(o.x + k * 4.0, ridge - 1.6, 4.0, 3.2) if horiz else Rect2(ridge - 1.6, o.y + k * 4.0, 3.2, 4.0)
						_block(cap, shade.darkened(0.45), up.call(cap.get_center()))
						_block(cap.grow_individual(-0.2, 0, -0.2, 0) if horiz else cap.grow_individual(0, -0.2, 0, -0.2), shade, EAVE + RISE + 0.9)
			var hp := map.roof_at(c)
			if hp < 70.0:
				_battered(c, hp <= 40.0, has)
		for c in covered:
			_edges(c, r, tone, flat, up, has)
		_decor(map, r, kind, has)


	## Shell-battered: soot, and slates blown off, showing the battens.
	func _battered(c: Vector2i, heavy: bool, has: Callable) -> void:
		var o := Vector2(c) * C
		var x := c.x
		var y := c.y
		for k in (3 if heavy else 2):
			_stain(o + Vector2(_h(x, y, 60 + k), _h(x, y, 70 + k)) * C, 9.0 + _h(x, y, 80 + k) * 12.0, Color(0.03, 0.025, 0.02, 0.62 if heavy else 0.42), x * 3 + y + k, has)
		for k in (4 if heavy else 2):
			var p := o + Vector2(_h(x, y, 10 + k), _h(x, y, 20 + k)) * (C - 4.0) + Vector2(2, 2)
			var ang := _h(x, y, 90 + k) * TAU
			var sz := 1.0 + _h(x, y, 100 + k) * 2.4
			var pts := PackedVector2Array()
			for v in 7:  # an irregular gap where slates have gone
				var va := ang + v * TAU / 7.0 + (_h(x * 7 + v, y, 110 + k) - 0.5) * 0.6
				pts.append(p + Vector2.from_angle(va) * sz * (0.5 + _h(x, y * 7 + v, 120 + k) * 0.8))
			draw_colored_polygon(pts, _z(-1.5) if relief else Color(0.07, 0.062, 0.055, 0.9))
			if not relief:
				draw_line(p - Vector2.from_angle(ang) * sz, p + Vector2.from_angle(ang) * sz, Color(0.17, 0.13, 0.095, 0.8), 0.5)


	## Edges: eaves (or a flat roof's stone coping) at the building's edge, ragged broken edges round holes.
	func _edges(c: Vector2i, r: Rect2i, tone: Color, flat: bool, up: Callable, has: Callable) -> void:
		var o := Vector2(c) * C
		var x := c.x
		var y := c.y
		var centre := o + Vector2(C, C) * 0.5
		var z: float = up.call(centre)
		var hole := _z(-6.0) if relief else HOLE
		var hole_side := {}
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			if has.call(c + d):
				continue
			var a := centre + (Vector2(d) + Vector2(d).orthogonal().abs() * -1.0) * C * 0.5
			var b := centre + (Vector2(d) + Vector2(d).orthogonal().abs()) * C * 0.5
			if r.has_point(c + d):
				hole_side[d] = true
				_ragged_edge(a, b, d, x, y, tone.darkened(0.12), z)
			elif flat:
				for k in 2:  # coping stones
					var along := (b - a) * 0.5
					var p0 := a + along * k
					var stone := Rect2(p0, along).abs().expand(p0 - Vector2(d) * 2.6)
					var shade := Color(0.29, 0.28, 0.26).darkened(_h(x * 2 + k, y, 9 + d.x * 2 + d.y) * 0.25)
					_block(stone, shade.darkened(0.4), EAVE)
					_block(stone.grow(-0.25), shade, EAVE + 2.0)
			else:
				_block(Rect2(a, b - a).abs().expand(a - Vector2(d) * 1.1), tone.darkened(0.42), EAVE - 0.5)  # the gutter
		# a corner between two broken edges is bitten away rather than left square
		for pair in [[Vector2i(1, 0), Vector2i(0, 1)], [Vector2i(1, 0), Vector2i(0, -1)], [Vector2i(-1, 0), Vector2i(0, 1)], [Vector2i(-1, 0), Vector2i(0, -1)]]:
			if hole_side.has(pair[0]) and hole_side.has(pair[1]):
				var corner: Vector2 = centre + Vector2(pair[0] + pair[1]) * C * 0.5
				var s1: float = 3.0 + _h(x, y, 130 + pair[0].x + pair[1].y * 3) * 5.0
				var s2: float = 3.0 + _h(x, y, 140 + pair[0].x + pair[1].y * 3) * 5.0
				draw_primitive(PackedVector2Array([corner, corner - Vector2(pair[0]) * s1, corner - Vector2(pair[1]) * s2]),
					PackedColorArray([hole, hole, hole]), PackedVector2Array())
		# the inside corner of a hole: broken slates from both sides meet across it
		for dd in [Vector2i(1, 1), Vector2i(1, -1), Vector2i(-1, 1), Vector2i(-1, -1)]:
			var diag: Vector2i = c + dd
			if r.has_point(diag) and not has.call(diag) and has.call(c + Vector2i(dd.x, 0)) and has.call(c + Vector2i(0, dd.y)):
				var corner: Vector2 = centre + Vector2(dd) * C * 0.5
				var s1: float = 3.0 + _h(x, y, 150 + dd.x + dd.y * 3) * 6.0
				var s2: float = 3.0 + _h(x, y, 160 + dd.x + dd.y * 3) * 6.0
				var sc := _z(z) if relief else tone.darkened(0.12)
				draw_primitive(PackedVector2Array([corner, corner + Vector2(dd.x, 0) * s1, corner + Vector2(0, dd.y) * s2]),
					PackedColorArray([sc, sc, sc]), PackedVector2Array())


	## On top of the roof: chimneys, skylights and vents by what the building is, and a sign
	## over the front for shops, taverns and works.
	func _decor(map: BattleMap, r: Rect2i, kind: String, has: Callable) -> void:
		for p in roofs.chimneys(index):
			if has.call(map.cell_of(p)):
				_stain(p + Vector2(3, 3), 12.0, Color(0.03, 0.026, 0.022, 0.6), index, has)
				_put("chimney1" if kind == "industry" else "chimney0", p)
		if kind == "chapel":
			_chapel_spire(map, r)
		if kind == "factorium":
			_factorium_crown(map, r)
		if kind == "bunker":
			_bunker_top(map, r)
		if kind == "warehouse":
			# a long strip of skylights down the ridge
			var horiz := r.size.x >= r.size.y
			var n := (r.size.x if horiz else r.size.y) - 4
			for k in n:
				var c := Vector2i(r.position.x + 2 + k, r.position.y + r.size.y / 2) if horiz else Vector2i(r.position.x + r.size.x / 2, r.position.y + 2 + k)
				if has.call(c) and k % 3 != 2:
					_put("skylight%d" % (1 if _h(index, k, 403) < 0.4 else 0), Vector2(c) * C + Vector2(8, 8), 0.0 if horiz else PI * 0.5, Vector2(1.15, 0.95))
		if kind == "shop" or kind == "office" or kind == "industry":
			for k in 5:
				var c := Vector2i(r.position.x + 2 + int(_h(index, k, 400) * maxi(1, r.size.x - 4)), r.position.y + 2 + int(_h(k, index, 401) * maxi(1, r.size.y - 4)))
				if not has.call(c):
					continue
				if k < 3:
					_put("skylight%d" % (1 if _h(index, k, 402) < 0.5 else 0), Vector2(c) * C + Vector2(8, 8), 0.0 if _h(k, index, 404) < 0.5 else PI * 0.5)
				elif kind != "industry":
					_put("vent", Vector2(c) * C + Vector2(8, 8), k * 1.0, Vector2.ONE * 0.9)
		var nm: String = map.building_name[index] if index < map.building_name.size() else ""
		if nm == "":
			return
		# a small sign board on an iron bracket, jutting out over the street from the front wall
		var front: int = map.building_front[index]
		var rc := Vector2(r.position * C) + Vector2(r.size * C) * 0.5
		var off := (r.size.x if front < 2 else r.size.y) * C * (0.2 + _h(index, 0, 420) * 0.3)
		var at: Vector2
		var outd: Vector2
		match front:
			0:
				at = Vector2(rc.x - off, r.position.y * C)
				outd = Vector2(0, -1)
			1:
				at = Vector2(rc.x + off, r.end.y * C)
				outd = Vector2(0, 1)
			2:
				at = Vector2(r.position.x * C, rc.y - off)
				outd = Vector2(-1, 0)
			_:
				at = Vector2(r.end.x * C, rc.y + off)
				outd = Vector2(1, 0)
		draw_line(at, at + outd * 9.0, _z(0.0) if relief else Color(0.11, 0.1, 0.09), 1.0)  # the bracket
		var board := Rect2(at + outd * 3.0 - outd.orthogonal().abs() * 3.5, outd.abs() * 5.0 + outd.orthogonal().abs() * 7.0)
		if outd.x + outd.y < 0.0:
			board.position += outd * 5.0
		var wood := Color(0.17, 0.115, 0.09) if kind == "tavern" else (Color(0.125, 0.145, 0.125) if kind == "shop" else Color(0.16, 0.16, 0.16))
		_block(board, Color(0.26, 0.215, 0.145), 0.5)
		_block(board.grow(-0.7), wood, 0.0)


	## The bunker's top: sandbags along its edges (a gap at the doorway), an armoured periscope cupola, and a
	## ledge jutting out over the firing slit.
	func _bunker_top(map: BattleMap, r: Rect2i) -> void:
		var rr := Rect2(Vector2(r.position * C), Vector2(r.size * C))
		var fr: int = map.building_front[index]
		var back: int = [1, 0, 3, 2][fr]
		var mids := [Vector2(rr.get_center().x, rr.position.y), Vector2(rr.get_center().x, rr.end.y),
				Vector2(rr.position.x, rr.get_center().y), Vector2(rr.end.x, rr.get_center().y)]
		var door: Vector2 = mids[back]
		var corners := [[rr.position, Vector2(rr.end.x, rr.position.y)], [Vector2(rr.position.x, rr.end.y), rr.end],
				[rr.position, Vector2(rr.position.x, rr.end.y)], [Vector2(rr.end.x, rr.position.y), rr.end]]
		for edge in 4:
			var a: Vector2 = corners[edge][0]
			var b: Vector2 = corners[edge][1]
			var along := (b - a).normalized()
			var inward := (rr.get_center() - (a + b) * 0.5).normalized()
			for row in 2:  # two staggered rows, like the sandbag walls
				var n := int(a.distance_to(b) / 6.6)
				for k in n:
					var q := a.lerp(b, (k + 0.5 + row * 0.5) / (n + row * 0.5)) + inward * (4.0 + row * 4.3)
					if edge == back and q.distance_to(door + inward * 4.0) < 9.0:
						continue  # the doorway
					var v := _h(index, k + edge * 10 + row * 50, 410)
					_put("bag%d" % (int(v * 40.0) % 4), q, along.angle() + (v - 0.5) * 0.3, Vector2.ONE, Color.WHITE.darkened(v * 0.3))
		# the doorway: a dark opening in the back wall under a concrete lintel, steps going down
		var din := (rr.get_center() - door).normalized()
		var dacross := din.orthogonal()
		draw_colored_polygon(PackedVector2Array([door + dacross * 6.0, door - dacross * 6.0, door - dacross * 6.0 + din * 6.0, door + dacross * 6.0 + din * 6.0]),
				_z(-4.0) if relief else Color(0.03, 0.03, 0.03))
		if not relief:
			for k in 3:  # steps down into the dark
				var sp := door + din * (1.5 + k * 1.6)
				draw_line(sp + dacross * 5.0, sp - dacross * 5.0, Color(0.2, 0.2, 0.185, 0.8 - k * 0.25), 0.8)
		for sgn in [-1.0, 1.0]:  # door posts
			_block(Rect2(door + dacross * sgn * 7.0 - Vector2(1.5, 1.5), Vector2(3, 3)), Color(0.33, 0.325, 0.3), 4.0)
		var outd := (mids[fr] - rr.get_center()).normalized() as Vector2
		var wide := (corners[fr][1] - corners[fr][0]) as Vector2
		var band := Rect2(corners[fr][0], wide).expand(corners[fr][0] + outd * 5.0)
		_block(band, Color(0.012, 0.012, 0.012, 0.85), -6.0)  # the slit in deep shade under the ledge
		var n := int(wide.length() / 8.0)
		for k in n:  # the ledge, cast in lengths
			var p0: Vector2 = corners[fr][0] + wide * k / n
			var piece := Rect2(p0 + outd * 1.0, wide / n).expand(p0 - outd * 4.0)
			var shade := Color(0.345, 0.335, 0.305).darkened(_h(index, k, 411) * 0.14)
			_block(piece, shade.darkened(0.2), 3.6)
			_block(piece.grow(-0.2), shade, 3.8)
		_put("cupola", rr.get_center(), outd.angle() + PI * 0.5)


	## The chapel's crown: iron cresting along the ridge, a pinnacle at each corner, and an
	## octagonal tower at the west end rising to a leaded spire, its shadow thrown long across the
	## roof and the square.
	func _chapel_spire(_map: BattleMap, r: Rect2i) -> void:
		var rr := Rect2(Vector2(r.position * C), Vector2(r.size * C))
		var cy := rr.get_center().y
		var x := rr.position.x + 100.0
		while x < rr.end.x - 24.0:
			if _h(int(x), 0, 430) > 0.15:
				_block(Rect2(x - 0.7, cy - 2.6, 1.4, 5.2), Color(0.16, 0.15, 0.135), 8.0)
				_block(Rect2(x - 0.9, cy - 0.9, 1.8, 1.8), Color(0.3, 0.25, 0.16), 9.5)
			x += 8.0
		for p in [rr.position + Vector2(6, 6), Vector2(rr.end.x - 6, rr.position.y + 6), Vector2(rr.position.x + 6, rr.end.y - 6), rr.end - Vector2(6, 6)]:
			_put("pinnacle", p)
		var tc := Vector2(rr.position.x + 3.2 * C, cy)
		_long_shadow(tc, 38.0, 3.0, Vector2(78, 91))
		_put("spire", tc)


	## The Prime Factorium's roof: rows of sawtooth skylights (their glass mostly gone), a great
	## brass drive-wheel emblem on the ridge, and two tall round smokestacks at the west end
	## throwing long shadows.
	func _factorium_crown(map: BattleMap, r: Rect2i) -> void:
		var rr := Rect2(Vector2(r.position * C), Vector2(r.size * C))  # (the main hall)
		var cy := rr.get_center().y
		# sawtooth skylight rows across the machine hall (only where there's roof: not over the yard)
		for cx in range(r.position.x + 11, r.end.x - 1, 3):
			for cyy in range(r.position.y + 1, r.end.y - 1):
				var cell := Vector2i(cx, cyy)
				if map.roof_at(cell) <= 0.0:
					continue
				var o := Vector2(cell) * C
				if relief:
					var lo := _z(3.0)
					var hi := _z(9.0)
					draw_polygon(PackedVector2Array([o + Vector2(2, 0), o + Vector2(12, 0), o + Vector2(12, C), o + Vector2(2, C)]), PackedColorArray([lo, hi, hi, lo]))
					continue
				draw_rect(Rect2(o.x + 2, o.y, 11, C), Color(0.15, 0.14, 0.13))
				for k in 3:  # panes: broken, blind with soot, or still in
					var v := _h(cx, cyy * 3 + k, 41)
					var glass := Color(0.05, 0.048, 0.046) if v < 0.35 else Color(0.075, 0.08, 0.082).lightened((v - 0.35) * 0.09)
					draw_rect(Rect2(o.x + 3.2, o.y + 0.5 + k * 5.33, 7.6, 4.4), glass)
				draw_rect(Rect2(o.x + 11.4, o.y, 1.6, C), Color(0.21, 0.2, 0.187))
		_put("emblem", Vector2(rr.position.x + 5.5 * C, cy), 0.2, Vector2.ONE * 1.05)  # over the engine room
		for sy in [rr.position.y + 2.6 * C, rr.end.y - 2.6 * C]:
			var sc := Vector2(rr.position.x + 2.6 * C, sy)
			_long_shadow(sc, 24.0, 21.0, Vector2(72, 84))
			_put("stack", sc)
