class_name MapView
extends Node2D
## Shows the battlefield. The map is cut into tiles; each is painted by a MapPainter
## into a texture at twice the map's resolution once at the start, and painted again
## whenever a wall in or near it is damaged or falls. A HeightPainter paints how high everything in
## it stands; from that come the sun's shadows and the shade in corners (map_compose.gdshader) and
## a normal map, so lights pick out walls, rubble and craters in relief. Both are painted a cell
## wider all round than the tile, so what stands next door casts its shadow in. Without a screen
## (headless tests) nothing is painted.

var use_normals := true
var _where := ""  # for the crash breadcrumbs
var SCALE := 2.0  # map pixels drawn per world pixel (detail level)
var BATCH := 4  # tiles prepared at once (1 on phones: each tile is a lot of drawing for one frame)
const CHUNK := Vector2i(20, 20)  # tile size in cells
## When walls are damaged only small patches around the damage are repainted and laid
## over the big tiles, so a shell landing doesn't stall the game repainting whole tiles.
const PATCH := Vector2i(5, 5)
var patches := {}  # Vector2i patch -> Sprite2D (drawn over the tiles)

var map: BattleMap
var enabled := true
var ready_drawn := false
var tiles_total := 1  # for the loading bar
var tiles_done := 0
var sprites := {}  # Vector2i tile -> Sprite2D
var occluders := {}  # row -> Array of LightOccluder2D: walls cast shadows from lights
var dirty := {}
var dirty_rows := {}  # rows whose walls' shadow shapes need remaking
var baking := false
var cover: Texture2D      # where there's grass, gravel and tarmac, for the ground's shader
const MARGIN := 1         # cells painted round each tile
var land: Texture2D       # the height of the ground at each cell, on hilly maps
var ground_mats := []     # the ground's material: colour, height
var compose_shader: Shader = preload("res://scripts/map_compose.gdshader")
var normal_shader: Shader = preload("res://scripts/normal_from_height.gdshader")


func setup(m: BattleMap) -> void:
	map = m
	map.cells_changed.connect(_on_cells_changed)
	if DisplayServer.get_name() == "headless":
		enabled = false
		return
	if not Settings.on("bake", true):
		# minimal mode: a plain flat map, no off-screen drawing at all
		var flat := FlatMap.new()
		flat.map = map
		add_child(flat)
		ready_drawn = true
		Settings.stage("flat map shown (%s)" % Settings.summary())
		return
	Settings.stage("making the ground")
	_make_ground()
	var all: Array = []
	tiles_done = 0
	for cx in ceili(float(BattleMap.W) / CHUNK.x):
		for cy in ceili(float(BattleMap.H) / CHUNK.y):
			all.append(Vector2i(cx, cy))
	if Settings.on("shadows", not Settings.is_phone()):
		for y in BattleMap.H:
			_build_occluders(y)
	tiles_total = all.size()
	SCALE = Settings.detail()
	use_normals = Settings.on("normals", true)
	BATCH = Settings.batch()
	for i in range(0, all.size(), BATCH):
		_where = "map tiles %d-%d of %d (%s)" % [i + 1, mini(i + BATCH, all.size()), all.size(), Settings.summary()]
		await _bake(all.slice(i, i + BATCH))
		tiles_done = mini(i + BATCH, all.size())
		if BATCH == 1:
			for f in 3:
				await get_tree().process_frame  # let the phone's graphics catch up between tiles
	_make_patch_kit()
	Settings.stage("map ready (%s)" % Settings.summary())
	ready_drawn = true


## One occluder per run of wall cells in a row, so fires and explosions throw
## shadows past walls and light spills through gaps and doorways.
func _build_occluders(y: int) -> void:
	for o in occluders.get(y, []):
		o.queue_free()
	var list: Array = []
	var x := 0
	while x < BattleMap.W:
		if map.get_t(Vector2i(x, y)) != BattleMap.T.WALL:
			x += 1
			continue
		var x0 := x
		while x < BattleMap.W and map.get_t(Vector2i(x, y)) == BattleMap.T.WALL:
			x += 1
		var poly := OccluderPolygon2D.new()
		var c := float(BattleMap.CELL)
		# matches the raised top of the wall as drawn, so lights in front still reach its face
		var lift := MapPainter.WALL_H
		poly.polygon = PackedVector2Array([Vector2(x0 * c, y * c - lift), Vector2(x * c, y * c - lift),
				Vector2(x * c, (y + 1) * c - lift), Vector2(x0 * c, (y + 1) * c - lift)])
		var occ := LightOccluder2D.new()
		occ.occluder = poly
		add_child(occ)
		list.append(occ)
	occluders[y] = list


## The ground's materials, and the picture of what covers it: four pixels to a cell, red for grass,
## green for gravel paths, blue for tarmac.
func _make_ground() -> void:
	const K := 4
	var img := Image.create(BattleMap.W * K, BattleMap.H * K, false, Image.FORMAT_RGB8)
	for pk in map.parks:
		img.fill_rect(Rect2i(pk.position * K, pk.size * K), Color(1, 0, 0))
		var mid: Vector2i = pk.get_center()
		for path in [Rect2i(pk.position.x, mid.y - 1, pk.size.x, 2), Rect2i(mid.x - 1, pk.position.y, 2, pk.size.y)]:
			img.fill_rect(Rect2i(path.position * K, path.size * K), Color(0, 1, 0))
	for rd: Rect2 in map.roads:
		img.fill_rect(Rect2i((rd.position / BattleMap.CELL * K).round(), (rd.size / BattleMap.CELL * K).round()), Color(0, 0, 1))
	if map.map_type == "ridge":
		_cover_ridge(img, K)
	if map.hilly:
		land = ImageTexture.create_from_image(land_image(map))
	img.generate_mipmaps()
	cover = ImageTexture.create_from_image(img)
	for heights in [false, true]:
		var mat := ShaderMaterial.new()
		mat.shader = preload("res://scripts/ground.gdshader")
		mat.set_shader_parameter("cover", cover)
		for t in ["earth", "grass", "gravel", "asphalt"]:
			mat.set_shader_parameter(t, MapPainter.art("ground_meadow" if t == "grass" and map.map_type == "ridge" else "ground_" + t))
		mat.set_shader_parameter("world_size", map.world_size())
		mat.set_shader_parameter("relief", heights)
		mat.set_shader_parameter("ground_height", MapPainter.GROUND)
		ground_mats.append(mat)


## The height of the ground at each cell, as a picture (one pixel a cell).
static func land_image(m: BattleMap) -> Image:
	var data := m.zs.to_byte_array()
	var img := Image.create_from_data(BattleMap.W, BattleMap.H, false, Image.FORMAT_RF, data)
	img.convert(Image.FORMAT_RH)  # (which every graphics card can blend between)
	return img


## Grass all over, trodden to mud round the trenches, bunkers and shell holes and in odd patches,
## with stony cart tracks.
func _cover_ridge(img: Image, k: int) -> void:
	img.fill(Color(1, 0, 0))
	var bare := Color(0, 0, 0)
	var r := RandomNumberGenerator.new()
	r.seed = map.map_seed
	var worn := FastNoiseLite.new()
	worn.seed = map.map_seed
	worn.frequency = 0.045
	for y in BattleMap.H:
		for x in BattleMap.W:
			var t := map.get_t(Vector2i(x, y))
			if t == BattleMap.T.TRENCH:
				img.fill_rect(Rect2i(x * k - r.randi_range(2, 6), y * k - r.randi_range(2, 6), k + 8, k + 8), bare)
			elif t == BattleMap.T.CRATER or t == BattleMap.T.FLOOR or t == BattleMap.T.WALL:
				img.fill_rect(Rect2i(x * k - 3, y * k - 3, k + 5, k + 5), bare)
			elif worn.get_noise_2d(x, y) > 0.42 or (t == BattleMap.T.WIRE and r.randf() < 0.3):
				img.fill_rect(Rect2i(x * k, y * k, k, k), bare)
	# softened, so that the ground's shader can fray the edges
	img.resize(BattleMap.W * 2, BattleMap.H * 2, Image.INTERPOLATE_BILINEAR)
	img.resize(BattleMap.W * k, BattleMap.H * k, Image.INTERPOLATE_CUBIC)
	for t in map.tracks:
		for p in t:
			var c := Vector2i(p * k)
			for d in [[-4, -2, 8, 4], [-3, -3, 6, 6], [-2, -4, 4, 8]]:  # (near enough round)
				img.fill_rect(Rect2i(c.x + d[0], c.y + d[1], d[2], d[3]), Color(0, 1, 0))


## Tells a tile's or patch's shader which part of the hills it lies on.
func _lay_on_land(r: ColorRect, rect: Rect2i) -> void:
	if land == null:
		return
	var mat: ShaderMaterial = r.material
	var whole := Vector2(BattleMap.W, BattleMap.H)
	mat.set_shader_parameter("land", land)
	mat.set_shader_parameter("land_texel", Vector2.ONE / whole)
	mat.set_shader_parameter("land_top", map.z_top)
	var from := Vector2(rect.position) / whole
	var size := Vector2(rect.size) / whole
	mat.set_shader_parameter("land_at", Vector4(from.x, from.y, size.x, size.y))


## A rectangle that works something out from a painted colour picture and height picture (each with
## the margin round it) for the part inside the margin.
func _worked_out(shader: Shader, colours: Texture2D, heights: Texture2D, size: Vector2i) -> ColorRect:
	var full := Vector2(size) + Vector2.ONE * MARGIN * BattleMap.CELL * SCALE * 2.0
	var mat := ShaderMaterial.new()
	mat.shader = shader
	mat.set_shader_parameter("colour_tex", colours)
	mat.set_shader_parameter("height_tex", heights)
	mat.set_shader_parameter("from", Vector2.ONE * MARGIN * BattleMap.CELL * SCALE / full)
	mat.set_shader_parameter("size", Vector2(size) / full)
	if shader == compose_shader:
		mat.set_shader_parameter("unit", Vector2.ONE * SCALE / full)
		mat.set_shader_parameter("per_unit", MapPainter.PER_UNIT)
	else:
		mat.set_shader_parameter("texel", Vector2.ONE / full)
	var r := ColorRect.new()
	r.size = Vector2(size)
	r.material = mat
	return r


func _tile_cells(k: Vector2i, size := CHUNK) -> Rect2i:
	var r := Rect2i(k * size, size)
	return r.intersection(Rect2i(0, 0, BattleMap.W, BattleMap.H))


## Paint the given tiles.
func _bake(keys: Array) -> void:
	var jobs: Array = []
	for k in keys:
		var rect := _tile_cells(k, CHUNK)
		var size := Vector2i(Vector2(rect.size * BattleMap.CELL) * SCALE)
		var wide := size + Vector2i(Vector2.ONE * MARGIN * BattleMap.CELL * SCALE * 2.0)
		var vp := _viewport(wide)
		vp.add_child(_painter(MapPainter.new(), rect))
		var hvp := _viewport(wide)
		hvp.add_child(_painter(HeightPainter.new(), rect))
		jobs.append({"key": k, "rect": rect, "size": size, "paint": vp, "heights": hvp})
	Settings.stage(_where + ": drawing colour tiles")
	await RenderingServer.frame_post_draw
	Settings.stage(_where + ": colour tiles drawn")
	# second pass: put each tile's colours and heights together, and work out its normal map
	for j in jobs:
		j.final = _viewport(j.size)
		var whole := _worked_out(compose_shader, j.paint.get_texture(), j.heights.get_texture(), j.size)
		_lay_on_land(whole, j.rect)
		j.final.add_child(whole)
		if use_normals:
			j.normals = _viewport(j.size)
			j.normals.add_child(_worked_out(normal_shader, j.paint.get_texture(), j.heights.get_texture(), j.size))
	await RenderingServer.frame_post_draw
	Settings.stage(_where + ": shadows and normal maps drawn")
	Settings.stage(_where + ": reading tiles back")
	for j in jobs:
		var img: Image = j.final.get_texture().get_image()
		img.generate_mipmaps()
		var tex := CanvasTexture.new()
		tex.diffuse_texture = ImageTexture.create_from_image(img)
		if use_normals:
			var nimg: Image = j.normals.get_texture().get_image()
			nimg.generate_mipmaps()
			tex.normal_texture = ImageTexture.create_from_image(nimg)
		tex.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		var k: Vector2i = j.key
		var store: Dictionary = sprites
		var spr: Sprite2D = store.get(k)
		if spr == null:
			spr = Sprite2D.new()
			spr.centered = false
			spr.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
			spr.scale = Vector2(1.0 / SCALE, 1.0 / SCALE)
			var rect: Rect2i = j.rect
			spr.position = Vector2(rect.position * BattleMap.CELL)
			add_child(spr)
			store[k] = spr
		spr.texture = tex
		if "--debug-normals" in OS.get_cmdline_user_args():
			spr.texture = tex.normal_texture  # test aid: show the normal maps themselves
		for vp in ["paint", "heights", "final", "normals"]:
			if j.has(vp):
				j[vp].queue_free()


## Repair patches. Phones' graphics drivers crashed when off-screen drawing surfaces were
## made and freed over and over mid-battle (twice, both times while a repair was being
## drawn), so one set is made when the map is ready and reused for every repair: paint the
## patch into it, then copy the result into plain images for the patch's sprite.
var kit := {}  # the viewports: paint, heights, final (the two put together) and normals
var patches_done := 0


func _make_patch_kit() -> void:
	var size := Vector2i(Vector2(PATCH * BattleMap.CELL) * SCALE)
	var wide := size + Vector2i(Vector2.ONE * MARGIN * BattleMap.CELL * SCALE * 2.0)
	kit = {"paint": _viewport(wide), "heights": _viewport(wide), "final": _viewport(size)}
	kit.final.add_child(_worked_out(compose_shader, kit.paint.get_texture(), kit.heights.get_texture(), size))
	if use_normals:
		kit.normals = _viewport(size)
		kit.normals.add_child(_worked_out(normal_shader, kit.paint.get_texture(), kit.heights.get_texture(), size))
	for vp in kit.values():
		vp.render_target_update_mode = SubViewport.UPDATE_DISABLED


func _bake_patch(k: Vector2i) -> void:
	var rect := _tile_cells(k, PATCH)
	var vp: SubViewport = kit.final
	var nvp: SubViewport = kit.get("normals")
	var painter := _painter(MapPainter.new(), rect)
	kit.paint.add_child(painter)
	kit.paint.render_target_update_mode = SubViewport.UPDATE_ONCE
	# (its heights a frame later, so no frame has both to draw)
	Settings.stage(_where + ": drawing")
	await RenderingServer.frame_post_draw
	if not is_instance_valid(vp):
		return
	var hpainter := _painter(HeightPainter.new(), rect)
	kit.heights.add_child(hpainter)
	kit.heights.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	if not is_instance_valid(vp):
		return
	Settings.stage(_where + ": putting it together")
	_lay_on_land(vp.get_child(0), Rect2i(k * PATCH, PATCH))
	vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	if nvp != null:
		nvp.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	if not is_instance_valid(vp):
		return  # the battle was left mid-repair
	Settings.stage(_where + ": copying it into images")
	var t0 := Time.get_ticks_usec()
	var tex := CanvasTexture.new()
	tex.diffuse_texture = ImageTexture.create_from_image(vp.get_texture().get_image())
	if nvp != null:
		tex.normal_texture = ImageTexture.create_from_image(nvp.get_texture().get_image())
	painter.queue_free()
	hpainter.queue_free()
	var spr: Sprite2D = patches.get(k)
	if spr == null:
		spr = Sprite2D.new()
		spr.centered = false
		spr.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		spr.scale = Vector2(1.0 / SCALE, 1.0 / SCALE)
		spr.position = Vector2(rect.position * BattleMap.CELL)
		add_child(spr)
		patches[k] = spr
		spr.visible = not "--hide-patches" in OS.get_cmdline_user_args()  # test aid
	spr.texture = tex
	if "--debug-normals" in OS.get_cmdline_user_args() and nvp != null:
		spr.texture = tex.normal_texture
	patches_done += 1
	if "--perf" in OS.get_cmdline_user_args():
		print("PERF copied patch %s into images in %.1f ms" % [k, (Time.get_ticks_usec() - t0) / 1000.0])


func _viewport(size: Vector2i) -> SubViewport:
	var vp := SubViewport.new()
	vp.size = size
	vp.transparent_bg = false
	vp.disable_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	vp.canvas_item_default_texture_repeat = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_REPEAT_ENABLED
	add_child(vp)
	return vp


func _painter(p: MapPainter, rect: Rect2i) -> MapPainter:
	p.map = map
	p.cells = rect.grow(MARGIN)
	p.scale = Vector2(SCALE, SCALE)
	p.position = -Vector2(p.cells.position * BattleMap.CELL) * SCALE
	# the bare ground, behind everything the painter draws. (Its corners are map positions: the shader goes by them.)
	var ground := Polygon2D.new()
	var r := Rect2(Vector2(p.cells.position * BattleMap.CELL), Vector2(p.cells.size * BattleMap.CELL))
	ground.polygon = PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)])
	ground.material = ground_mats[1 if p.relief else 0]
	ground.show_behind_parent = true
	p.add_child(ground)
	return p


func _on_cells_changed(cells: Array) -> void:
	if not enabled:
		return
	for ch in get_children():
		if ch is FlatMap:
			ch.queue_redraw()
			return
	for c in cells:
		dirty_rows[c.y] = true
	for c in cells:
		# walls are drawn raised and cast shadows, so neighbouring patches may need it too
		for d in [Vector2i(0, 0), Vector2i(-2, -2), Vector2i(2, -2), Vector2i(-2, 2), Vector2i(2, 2)]:
			var k := Vector2i((c.x + d.x) / PATCH.x, (c.y + d.y) / PATCH.y)
			if (c + d).x >= 0 and (c + d).y >= 0 and k.x * PATCH.x < BattleMap.W and k.y * PATCH.y < BattleMap.H:
				dirty[k] = true


func _process(_dt: float) -> void:
	if not dirty_rows.is_empty():
		# once a frame, however many blasts landed in it
		if Settings.on("shadows", not Settings.is_phone()):
			for y in dirty_rows:
				_build_occluders(y)
		dirty_rows.clear()
	if baking or not ready_drawn or dirty.is_empty() or kit.is_empty():
		return
	baking = true
	var keys := dirty.keys().slice(0, 1)  # one small patch at a time, so the work is spread over frames
	for k in keys:
		dirty.erase(k)
	_where = "repairing map patch %s (%d done, %d waiting)" % [keys[0], patches_done, dirty.size()]
	await _bake_patch(keys[0])
	baking = false
