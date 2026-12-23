class_name MapPainter
extends Node2D
## Paints one rectangular tile of the battlefield in detail. MapView renders each
## tile once into a texture at twice the map's resolution and paints it again when
## walls in it are damaged. It is fully deterministic: the same cell always looks the
## same, so a repaint only changes what was actually destroyed.
##
## The bare ground is a shader on a rectangle behind this node (scripts/ground.gdshader). Things on it
## are baked models from one sheet (`_sprite`, tools/sprites/scenery.py); floors, walls and
## paving are drawn here. HeightPainter runs the same code to paint everything's height, from which
## scripts/map_compose.gdshader works out shadows and shading: so nothing here draws its own shadow, and what's
## only colour (stains, cracks, soot) is skipped when `relief` is on.

const C := BattleMap.CELL
const T := BattleMap.T
const WALL_H := 6.0  # how far wall tops are raised above their base, in map pixels
const LOW_H := 2.5   # ...and a low wall's
const WALL_Z := 11.0  # how tall walls stand for their shadows
## Heights: map units above the ground as a grey value. The same numbers are in tools/sprites/scenery.py.
const GROUND := 0.30
const PER_UNIT := 0.045

var map: BattleMap
var cells: Rect2i
var relief := false  # painting heights, not colours (HeightPainter)
var rng := RandomNumberGenerator.new()

static var _art := {}


## One of the pictures in sprites/, kept once loaded.
static func art(picture: String) -> Texture2D:
	if not _art.has(picture):
		_art[picture] = load("res://sprites/%s.png" % picture)
	return _art[picture]


static func height(z: float) -> float:
	return clampf(GROUND + z * PER_UNIT, 0.0, 1.0)


# ---------------------------------------------------------------- helpers

func _seed(a: int, b: int, c: int) -> void:
	rng.seed = hash(Vector4i(a, b, c, map.map_seed))

func _h(a: int, b: int, c: int) -> float:
	return float(hash(Vector4i(a, b, c, map.map_seed)) % 100000) / 100000.0

func _blob(center: Vector2, r: float, squash: float, jag: float, seed_v: int) -> PackedVector2Array:
	var pts := PackedVector2Array()
	var n := 18
	for k in n:
		var a := k * TAU / n
		var rr := r * (1.0 + (_h(seed_v, k, 7) - 0.5) * jag)
		pts.append(center + Vector2(cos(a) * rr, sin(a) * rr * squash))
	return pts

func _cell_area() -> Rect2i:
	var r := cells.grow(2)
	return r.intersection(Rect2i(0, 0, BattleMap.W, BattleMap.H))

func _near(p: Vector2, reach: float) -> bool:
	var r := Rect2(Vector2(cells.position * C), Vector2(cells.size * C)).grow(reach)
	return r.has_point(p)

## draw_colored_polygon, but skipping shapes too thin or twisted to fill.
static var skipped := 0

func _poly(pts: PackedVector2Array, col: Color, uvs := PackedVector2Array(), tex: Texture2D = null) -> void:
	if pts.size() < 3 or Geometry2D.triangulate_polygon(pts).is_empty():
		skipped += 1
		return
	draw_colored_polygon(pts, col, uvs, tex)


## Lays a thing from the scenery sheet down at `at`, turned and scaled (a negative scale mirrors it).
## `sink`: how far below the ground it lies.
func _sprite(what: String, at: Vector2, turn := 0.0, grow := Vector2.ONE, tint := Color.WHITE, sink := 0.0) -> void:
	lay(self, what, at, turn, grow, tint)


## The same, on any canvas item (the roofs and the battle's scorch marks use the sheet too).
static func lay(on: CanvasItem, what: String, at: Vector2, turn: float, grow: Vector2, tint: Color, sheet := "scenery") -> void:
	var from: Rect2 = Scenery.AT[what]
	var size := from.size / Scenery.PX
	on.draw_set_transform(at, turn, grow)
	on.draw_texture_rect_region(art(sheet), Rect2(-size * 0.5, size), from, tint, false, true)
	on.draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)


## A soft stain of any colour, about r across from its middle.
func _stain(at: Vector2, r: float, col: Color, a: int, b: int) -> void:
	if not relief:
		_sprite("smudge%d" % (int(_h(a, b, 401) * 3.0) % 3), at, _h(a, b, 402) * TAU, Vector2(r, r * (0.6 + _h(a, b, 403) * 0.4)) / 13.0, col)


## The stone grain over r, a random part of it, so no two stones match.
func _grain(r: Rect2, a: int, b: int, alpha: float) -> void:
	var tex := art("ground_grain")
	var size := r.size * 2.0
	var room := Vector2(tex.get_width(), tex.get_height()) - size
	var off := Vector2(_h(a, b, 90) * room.x, _h(a, b, 91) * room.y).floor()
	draw_texture_rect_region(tex, r, Rect2(off, size), Color(1, 1, 1, alpha))


## The grain over a polygon, lined up with the world so neighbouring pieces of a wall join up.
func _tex_poly(pts: PackedVector2Array, a: int, b: int, alpha: float) -> void:
	var uvs := PackedVector2Array()
	var off := Vector2(_h(a, b, 95), _h(a, b, 96))
	for q in pts:
		uvs.append(q / 256.0 + off)
	_poly(pts, Color(1, 1, 1, alpha), uvs, art("ground_grain"))


## A flat stone, board or plate, z above the ground. (HeightPainter paints its height instead.)
func _slab(r: Rect2, col: Color, _z: float, a: int, b: int, grain := 1.0) -> void:
	draw_rect(r, col.darkened(0.5))  # the joint round it
	draw_rect(r.grow(-0.35), col)
	_grain(r, a, b, grain)


## One of the ground's surfaces over r, lined up with the world.
func _surface(picture: String, r: Rect2, tint: Color) -> void:
	var tex := art(picture)
	var from := Rect2(Vector2(fposmod(r.position.x * 2.0, tex.get_width()), fposmod(r.position.y * 2.0, tex.get_height())), r.size * 2.0)
	draw_texture_rect_region(tex, r, from, tint)


# ---------------------------------------------------------------- main

func _draw() -> void:
	var _t0 := Time.get_ticks_usec()
	_draw_all()
	if "--perf" in OS.get_cmdline_user_args() and cells.size.x < 10:
		print("PERF painted %s patch in %.1f ms (%s)" % [cells, (Time.get_ticks_usec() - _t0) / 1000.0, get_class()])


func _draw_all() -> void:
	var area := _cell_area()
	var each := func(what: Callable) -> void:
		for y in range(area.position.y, area.end.y):
			for x in range(area.position.x, area.end.x):
				what.call(Vector2i(x, y))
	_draw_roads()
	if map.plaza.has_area() and map.plaza.intersects(area.grow(2)):
		_draw_plaza()
	_draw_rails(area)
	for s in map.scorches:
		if _near(s[0], s[1] * 1.3):
			_draw_scorch(s[0], s[1])
	for pd in map.puddles:
		if _near(pd[0], pd[1] * 1.7):
			_draw_puddle(pd[0], pd[1], pd[2])
	each.call(func(c: Vector2i) -> void:
		if map.get_t(c) == T.OPEN:
			_draw_ground_scatter(c))
	for i in map.craters.size():
		var cr: Array = map.craters[i]
		if _near(cr[0], cr[1] * 1.6 + 12.0):
			_draw_crater(cr[0], cr[1], i)
	each.call(func(c: Vector2i) -> void:
		var t := map.get_t(c)
		if t == T.FLOOR or (t == T.RUBBLE and _indoors(c)):
			_draw_floor(c))
	if map.chapel.has_area() and map.chapel.intersects(area):
		_draw_chapel_floor()
	if not map.building_of.is_empty():
		each.call(func(c: Vector2i) -> void:
			if map.get_t(c) == T.FLOOR and not _is_fallen(c):
				var bi := map.building_of[c.y * BattleMap.W + c.x]
				if (bi > 0 or map.map_type == "ridge") and bi >= 0 and bi < map.building_kind.size():
					_draw_furnishing(c, bi, map.building_kind[bi]))
	each.call(func(c: Vector2i) -> void:
		var t := map.get_t(c)
		if t == T.RUBBLE:
			_draw_rubble(c)
		elif t == T.FLOOR and _is_fallen(c):
			_draw_foundation(c))  # a breach worn into a walkable gap
	each.call(func(c: Vector2i) -> void:
		if map.get_t(c) == T.TRENCH:
			_draw_spoil(c))
	each.call(func(c: Vector2i) -> void:
		if map.get_t(c) == T.TRENCH:
			_draw_trench(c))
	each.call(func(c: Vector2i) -> void:
		if map.get_t(c) == T.LOW:
			_draw_low(c))
	each.call(func(c: Vector2i) -> void:
		var t := map.get_t(c)
		if t == T.BUSH:
			_draw_bush(c)
		elif t == T.HEDGE:
			_draw_hedge(c)
		elif t == T.WIRE:
			_draw_wire(c)
		elif t == T.OPEN and not relief and map.crushed[c.y * BattleMap.W + c.x] != 0:
			_draw_crushed(c, map.crushed[c.y * BattleMap.W + c.x]))
	# wrecks and big objects, then the walls themselves from back to front
	for wk in map.wrecks:
		if wk[0].grow(2).intersects(area):
			_draw_wreck(wk[0], wk[1])
	for pr in map.props:
		if pr.rect.grow(3).intersects(area):
			_draw_prop(pr)
	each.call(func(c: Vector2i) -> void:
		if map.is_wall(map.get_t(c)):
			_draw_wall(c)
			if map.get_t(c) == T.WINDOW:
				_draw_window(c))
	_draw_exteriors(area)


func _indoors(c: Vector2i) -> bool:
	for b in map.buildings:
		if b.has_point(c):
			return true
	return false


# ---------------------------------------------------------------- ground

func _on_road(p: Vector2) -> bool:
	return _in_road(p)


## Grit, stones and tufts of dead grass, in drifts: thick here, none there.
func _draw_ground_scatter(c: Vector2i) -> void:
	var drift := _h(c.x / 4, c.y / 4, 2) * 0.6 + _h((c.x + 2) / 5, (c.y + 3) / 5, 3) * 0.4
	var p := Vector2(c) * C + Vector2(_h(c.x, c.y, 4), _h(c.x, c.y, 5)) * C
	var road := _on_road(p)
	var turn := _h(c.x, c.y, 6) * TAU
	var roll := _h(c.x, c.y, 7)
	var k := int(_h(c.x, c.y, 8) * 12.0)
	if roll < (drift - 0.35) * (0.45 if road else 0.8):
		_sprite("pebbles%d" % (k % 4), p, turn, Vector2.ONE * (0.6 + _h(c.x, c.y, 9) * 0.5), Color(0.85, 0.85, 0.85, 0.9))
	elif roll > 0.985:
		_sprite("chunk%d" % (k % 8), p, turn, Vector2.ONE * 0.5, Color(0.85, 0.83, 0.8))
	elif not road and roll > 0.93 - (0.25 if _in_park(c) else 0.0):
		_sprite("tuft%d" % (k % 3), p, turn, Vector2.ONE * (0.6 + _h(c.x, c.y, 9) * 0.5))


func _in_park(c: Vector2i) -> bool:
	if map.map_type == "ridge":
		return not map.is_track(c)  # open grassland
	for pk in map.parks:
		if pk.has_point(c):
			return true
	return false


func _in_road(p: Vector2, except := -1) -> bool:
	for i in map.roads.size():
		if i != except and (map.roads[i] as Rect2).has_point(p):
			return true
	return false


## The streets: pavements of worn flagstones along each side, kerbs (broken off where another street
## crosses), what's left of the lane markings, and holes. (The tarmac itself is the ground's.)
func _draw_roads() -> void:
	var view := Rect2(Vector2(cells.position * C), Vector2(cells.size * C)).grow(20)
	# pavements first, so the streets lie over them at junctions
	for i in map.roads.size():
		var r: Rect2 = map.roads[i]
		var horiz := r.size.x > r.size.y
		for side in 2:
			var strip := Rect2(r.position.x, r.position.y - C if side == 0 else r.end.y, r.size.x, C) if horiz \
					else Rect2(r.position.x - C if side == 0 else r.end.x, r.position.y, C, r.size.y)
			if not strip.intersects(view):
				continue
			var length := strip.size.x if horiz else strip.size.y
			var s := 0.0
			while s < length:
				var slab := Rect2(strip.position + Vector2(s, 0), Vector2(C, C)) if horiz else Rect2(strip.position + Vector2(0, s), Vector2(C, C))
				s += C
				if not slab.intersects(view) or _in_road(slab.get_center()):
					continue
				var cc := map.cell_of(slab.get_center())
				var t := map.get_t(cc)
				if t != T.OPEN and t != T.RUBBLE and t != T.CRATER:
					continue
				if _h(cc.x, cc.y, 70) < 0.45:  # one big flag to the cell, or two laid across the pavement
					_paving(slab, 0.285, cc.x * 2, cc.y, 0.03)
					continue
				for half in 2:
					var flag := Rect2(slab.position + (Vector2(half * 8, 0) if horiz else Vector2(0, half * 8)), Vector2(8, C) if horiz else Vector2(C, 8))
					_paving(flag, 0.285, cc.x * 2 + half, cc.y, 0.03)
	for i in map.roads.size():
		var r: Rect2 = map.roads[i]
		if not r.intersects(view):
			continue
		var horiz := r.size.x > r.size.y
		var length := r.size.x if horiz else r.size.y
		var mid := r.get_center()
		# kerbs, in pieces so they stop at the junctions
		var s := 0.0
		while s < length:
			for edge in 2:
				var p := Vector2(r.position.x + s, r.position.y if edge == 0 else r.end.y - 2) if horiz \
						else Vector2(r.position.x if edge == 0 else r.end.x - 2, r.position.y + s)
				if view.has_point(p) and not _in_road(p + (Vector2(4, 1) if horiz else Vector2(1, 4)), i) \
						and not _in_road(p + (Vector2(4, -3) if horiz else Vector2(-3, 4)) if edge == 0 else p + (Vector2(4, 5) if horiz else Vector2(5, 4)), i):
					var v := _h(int(p.x), int(p.y), 71)
					if v > 0.1:
						var shade := 0.27 + v * 0.07
						_slab(Rect2(p, Vector2(8, 2.4) if horiz else Vector2(2.4, 8)), Color(shade, shade * 0.97, shade * 0.91), 1.0 + v * 0.3, int(p.x), int(p.y))
			s += 8.0
		if relief:
			continue
		s = 0.0
		while s < length:
			# the lane markings, mostly scuffed away, and stains
			var p := Vector2(r.position.x + s, mid.y) if horiz else Vector2(mid.x, r.position.y + s)
			if _near(p, 60) and not _in_road(p, i) and not _in_road(p + (Vector2(26, 0) if horiz else Vector2(0, 26)), i):
				_seed(int(s), int(r.position.x + r.position.y), 3)
				var k := 0.0
				while k < 26.0:
					var step := rng.randf_range(1.0, 3.5)
					if rng.randf() < 0.62:
						var off := rng.randf_range(-0.2, 0.2)
						var bit := Rect2(p + Vector2(k, off - 1.0), Vector2(step, 2.0)) if horiz else Rect2(p + Vector2(off - 1.0, k), Vector2(2.0, step))
						draw_rect(bit, Color(0.5, 0.46, 0.36, rng.randf_range(0.06, 0.3)))
					k += step
				var q := Vector2(r.position.x + s + rng.randf() * 64, r.position.y + rng.randf() * r.size.y) if horiz \
						else Vector2(r.position.x + rng.randf() * r.size.x, r.position.y + s + rng.randf() * 64)
				_stain(q, rng.randf_range(6, 16), Color(0.03, 0.028, 0.026, rng.randf_range(0.2, 0.55)), int(s), i)
			s += 64.0


## A paving stone: each its own shade and a little out of level; some cracked across, some gone, and dirt
## trodden over them.
func _paving(r: Rect2, shade: float, a: int, b: int, vary: float) -> void:
	var v := _h(a, b, 72)
	if v < 0.05:
		return  # gone: the earth shows
	shade += (_h(a, b, 73) - 0.5) * vary * 2.0
	var col := Color(shade, shade * 0.97, shade * 0.915)
	_slab(r, col, 0.45 + _h(a, b, 74) * 0.55, a, b, 0.85)
	if relief:
		return
	if v < 0.16:
		_seed(a, b, 75)
		var across := rng.randf() < 0.5
		var p0 := r.position + (Vector2(0, rng.randf()) if across else Vector2(rng.randf(), 0)) * r.size
		var p1 := r.position + (Vector2(1, rng.randf()) if across else Vector2(rng.randf(), 1)) * r.size
		_crack(p0, p1, r, 0.7, col)
	elif v > 0.72:
		_stain(r.position + Vector2(_h(a, b, 76), _h(a, b, 77)) * r.size, 5.0 + _h(a, b, 78) * 9.0,
				Color(0.17, 0.148, 0.12, 0.6) if v > 0.8 else Color(0.05, 0.046, 0.04, 0.4), a, b)


## The chapel square: big worn flagstones, cracked and stained. (Round the factorium: an
## oil-stained concrete yard with painted lanes.)
func _draw_plaza() -> void:
	var pr := map.plaza
	var foundry := map.map_type == "foundry"
	var n := 3 if foundry else 1
	for x in range(pr.position.x, pr.end.x, n):
		for y in range(pr.position.y, pr.end.y, n):
			if not _cell_area().grow(2).has_point(Vector2i(x, y)):
				continue
			# flags of one or two cells, their joints broken from row to row
			var r := Rect2(Vector2(x, y) * C, Vector2(C, C) * n)
			if not foundry:
				var pair := posmod(x + y, 2)
				if _h((x - pair) , y, 80) < 0.55 and x - pair >= pr.position.x and x - pair + 1 < pr.end.x:
					if pair == 1:
						continue
					r.size.x *= 2.0
			_paving(r, 0.3 if foundry else 0.315, x, y, 0.035)
			if foundry and _h(x, y, 132) < 0.4:
				_stain(r.get_center() + Vector2(_h(x, y, 133) - 0.5, _h(x, y, 134) - 0.5) * 30.0, 10.0 + _h(x, y, 135) * 16.0, Color(0.03, 0.028, 0.025, 0.6), x, y)
	if not foundry or relief:
		return
	# painted lanes round the hall, nearly worn away
	var ch := Rect2(Vector2(map.chapel.grow(2).position * C), Vector2(map.chapel.grow(2).size * C))
	for lane in [ch, ch.grow(10)]:
		_worn_line(lane.position, Vector2(lane.end.x, lane.position.y))
		_worn_line(Vector2(lane.position.x, lane.end.y), lane.end)
		_worn_line(lane.position, Vector2(lane.position.x, lane.end.y))
		_worn_line(Vector2(lane.end.x, lane.position.y), lane.end)


## A painted line scuffed into scraps.
func _worn_line(a: Vector2, b: Vector2) -> void:
	var n := int(a.distance_to(b) / 2.5)
	for k in n:
		var v := _h(int(a.x) + k, int(a.y + b.y), 136) * 0.7 + _h((int(a.x) + k) / 9, int(a.y + b.y), 137) * 0.6
		if v > 0.55:
			draw_line(a.lerp(b, float(k) / n), a.lerp(b, (k + 1.0) / n), Color(0.45, 0.37, 0.17, (v - 0.5) * 0.75), 1.5)


## A bush: one of a few leafy models, turned its own way.
func _draw_bush(c: Vector2i) -> void:
	_sprite("bush%d" % (int(_h(c.x, c.y, 100) * 5.0) % 5), map.center_of(c) + Vector2(_h(c.x, c.y, 101) - 0.5, _h(c.x, c.y, 102) - 0.5) * 5.0,
			_h(c.x, c.y, 103) * TAU, Vector2.ONE * (0.85 + _h(c.x, c.y, 104) * 0.3), Color.WHITE.darkened(_h(c.x, c.y, 105) * 0.2))


## A hedge gone ragged with neglect, thick enough to run into its neighbours.
func _draw_hedge(c: Vector2i) -> void:
	_sprite("hedge%d" % (int(_h(c.x, c.y, 100) * 3.0) % 3), map.center_of(c) + Vector2(_h(c.x, c.y, 101) - 0.5, _h(c.x, c.y, 102) - 0.5) * 2.0,
			int(_h(c.x, c.y, 103) * 4.0) * PI * 0.5 + _h(c.x, c.y, 104) * 0.3, Vector2.ONE, Color.WHITE.darkened(_h(c.x, c.y, 105) * 0.15))


func _wire_linked(c: Vector2i) -> bool:
	return map.get_t(c) == T.WIRE


## Barbed wire: coils strung between iron pickets, along whichever way the run goes.
func _draw_wire(c: Vector2i) -> void:
	var along := Vector2(1, 0)
	var best := 0
	for d in [Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1), Vector2i(1, -1)]:
		var links := int(_wire_linked(c + d)) + int(_wire_linked(c - d))
		if links > best:
			best = links
			along = Vector2(d).normalized()
	var long := 1.41 if absf(along.x) > 0.1 and absf(along.y) > 0.1 else 1.0
	_sprite("wire%d" % (int(_h(c.x, c.y, 104) * 2.0) % 2), map.center_of(c), along.angle(), Vector2(long, 1.0))


## What's left after a vehicle drove over a bush, hedge or wire, or a shell burst on it.
func _draw_crushed(c: Vector2i, was: int) -> void:
	var o := Vector2(c) * C
	_seed(c.x, c.y, 106)
	if was == 20:
		# burnt away: a black scar of ash and charred stumps
		_poly(_blob(o + Vector2(8, 8), 9.0, 0.9, 0.45, c.x * 5 + c.y), Color(0.05, 0.04, 0.03, 0.7))
		for k in 5:
			var p := o + Vector2(rng.randf_range(2, 14), rng.randf_range(2, 14))
			draw_line(p, p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(2, 4), Color(0.12, 0.09, 0.07), 1.0)
			draw_circle(p, 0.8, Color(0.45, 0.42, 0.38, 0.6))  # ash
		return
	if was == T.WIRE:
		for k in 4:
			var p := o + Vector2(rng.randf_range(2, 14), rng.randf_range(4, 12))
			draw_arc(p, rng.randf_range(2, 4), rng.randf() * TAU, rng.randf() * TAU + 3.0, 8, Color(0.42, 0.4, 0.37, 0.8), 0.5)
		draw_line(o + Vector2(2, 9), o + Vector2(10, 12), Color(0.25, 0.2, 0.15), 1.2)  # a flattened picket
		return
	for k in (10 if was == T.HEDGE else 6):  # crushed branches and torn leaves
		var p := o + Vector2(rng.randf_range(1, 15), rng.randf_range(1, 15))
		draw_line(p, p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(2, 5), Color(0.3, 0.22, 0.13, 0.8), 0.8)
		draw_circle(p + Vector2(rng.randf_range(-2, 2), rng.randf_range(-2, 2)), rng.randf_range(1, 2), Color(0.15, 0.17, 0.11, 0.7))


func _draw_scorch(p: Vector2, r: float) -> void:
	if not relief:
		var a := int(p.x)
		var b := int(p.y)
		_sprite("scorch%d" % (a % 2), p, _h(a, b, 460) * TAU, Vector2.ONE * r / 22.0, Color(0.035, 0.03, 0.026, 0.75))
		_stain(p, r * 0.9, Color(0.04, 0.035, 0.03, 0.5), a, b)


func _draw_puddle(p: Vector2, r: float, squash: float) -> void:
	_sprite("puddle%d" % (int(p.x) % 3), p, _h(int(p.x), int(p.y), 461) * 0.8 - 0.4, Vector2(r, r * squash) / 14.5)


## A shell hole: the hole itself, bits thrown out round it, and in some, water at the bottom.
func _draw_crater(p: Vector2, r: float, idx: int) -> void:
	_sprite("crater%d" % (idx % 3), p, _h(idx, 0, 9) * TAU, Vector2.ONE * r / 32.0)
	if _h(idx, 1, 1) < 0.4:
		_sprite("puddle%d" % (idx % 3), p + Vector2(1, 1), _h(idx, 2, 9) * TAU, Vector2.ONE * r * 0.36 / 14.5, Color(0.9, 0.9, 0.9), 5.0)
	for k in 9:
		var a := _h(idx, k, 10) * TAU
		var at := p + Vector2.from_angle(a) * r * (1.05 + _h(idx, k, 11) * 0.5)
		if k % 3 == 0:
			_sprite("chunk%d" % (k % 8), at, a * 5.0, Vector2.ONE * (0.4 + _h(idx, k, 12) * 0.4), Color(0.8, 0.76, 0.7))
		else:
			_sprite("pebbles%d" % (k % 4), at, a * 7.0, Vector2.ONE * (0.6 + _h(idx, k, 12) * 0.6), Color(0.85, 0.8, 0.74))


# ---------------------------------------------------------------- buildings

func _draw_floor(c: Vector2i) -> void:
	if map.chapel.has_point(c):
		return  # the chapel has its own floor
	var o := Vector2(c) * C
	var bi := map.building_of[c.y * BattleMap.W + c.x] if not map.building_of.is_empty() else -1
	var kind: String = map.building_kind[bi] if bi >= 0 and bi < map.building_kind.size() else ""
	if kind == "home" or kind == "tavern" or kind == "office":
		# floorboards, four to a cell, each a few cells long
		for k in 4:
			var row := c.y * 4 + k
			var at := c.x + int(_h(row, 0, 13) * 3.0)
			var v := _h(at / 3, row, 11)
			if v < 0.03:
				if not relief:
					draw_rect(Rect2(o + Vector2(0, k * 4), Vector2(C, 4)), Color(0.045, 0.038, 0.03))  # a board gone
				else:
					draw_rect(Rect2(o + Vector2(0, k * 4), Vector2(C, 4)), Color(height(-3.0), height(-3.0), height(-3.0)))
				continue
			var col := Color(0.235, 0.187, 0.138).lerp(Color(0.2, 0.185, 0.165), _h(at / 3, row, 12)).lightened((v - 0.5) * 0.16)
			var board := Rect2(o + Vector2(0, k * 4), Vector2(C, 4))
			if relief:
				var z := height(0.5 + v * 0.3)
				draw_rect(board, Color(height(0), height(0), height(0)))
				draw_rect(board.grow_individual(0, -0.3, 0, -0.3), Color(z, z, z))
			else:
				draw_rect(board, col.darkened(0.45))
				draw_rect(board.grow_individual(0, -0.3, 0, -0.3), col)
				for g in 2:  # the grain of the wood
					var y := k * 4 + 1.0 + g * 1.4 + _h(at / 3, row, 14 + g) * 0.6
					draw_line(o + Vector2(0, y), o + Vector2(C, y), col.darkened(0.14), 0.4)
				_tex_poly(PackedVector2Array([board.position, board.position + Vector2(C, 0), board.end, board.position + Vector2(0, 4)]), 1, 1, 0.8)
				if at % 3 == 0:
					draw_line(o + Vector2(0.2, k * 4), o + Vector2(0.2, k * 4 + 4), Color(0.06, 0.05, 0.04), 0.5)
	else:
		# flagstones: each cell is one big slab or two long ones, laid in rows
		var slabs: Array = []
		if _h(c.x, c.y, 10) < 0.5:
			slabs.append(Rect2(o, Vector2(C, C)))
		elif (c.y % 2) == 0:
			slabs.append(Rect2(o, Vector2(C, C * 0.5)))
			slabs.append(Rect2(o + Vector2(0, C * 0.5), Vector2(C, C * 0.5)))
		else:
			slabs.append(Rect2(o, Vector2(C * 0.5, C)))
			slabs.append(Rect2(o + Vector2(C * 0.5, 0), Vector2(C * 0.5, C)))
		for k in slabs.size():
			_paving(slabs[k], 0.265, c.x * 2 + k, c.y, 0.045)
	if _h(c.x, c.y, 16) < 0.3:  # dirt, damp and soot
		_stain(o + Vector2(_h(c.x, c.y, 17), _h(c.x, c.y, 18)) * C, 7.0 + _h(c.x, c.y, 19) * 10.0,
				Color(0.05, 0.045, 0.038, 0.55) if _h(c.x, c.y, 20) < 0.6 else Color(0.25, 0.225, 0.19, 0.45), c.x, c.y)


## A crack with depth: a dark gap that is widest in the middle, a lit lip on its
## far side, small chips knocked out along it and a branch or two.
func _crack(p0: Vector2, p1: Vector2, bounds: Rect2, width: float, surface: Color) -> void:
	if relief:
		return
	var pts := PackedVector2Array()
	var n := 6
	var dir := (p1 - p0)
	var nrm := dir.orthogonal().normalized()
	for i in n + 1:
		var t := float(i) / n
		var jit := 0.0 if i == 0 or i == n else rng.randf_range(-1.6, 1.6)
		pts.append((p0 + dir * t + nrm * jit).clamp(bounds.position, bounds.end))
	var lip := surface.lightened(0.1)
	var gap := Color(0.04, 0.035, 0.03, 0.95)
	for i in n:
		var t := (i + 0.5) / n
		var w := width * (1.15 - absf(t - 0.5) * 1.5)
		draw_line(pts[i] + Vector2(0.45, 0.45), pts[i + 1] + Vector2(0.45, 0.45), lip, maxf(0.3, w * 0.6))
		draw_line(pts[i], pts[i + 1], gap, maxf(0.25, w))
	for i in range(1, n):
		if rng.randf() < 0.3:
			var p := pts[i]
			draw_colored_polygon(PackedVector2Array([p + Vector2(-0.8, -0.3), p + Vector2(0.6, -0.7), p + Vector2(0.3, 0.8)]), gap)
	for k in rng.randi_range(0, 2):
		var start := pts[rng.randi_range(1, n - 1)]
		var bdir := (dir.normalized() * 0.6 + nrm * (1.0 if rng.randf() < 0.5 else -1.0)).normalized()
		var mid := (start + bdir * rng.randf_range(1.5, 3.0) + nrm * rng.randf_range(-0.6, 0.6)).clamp(bounds.position, bounds.end)
		var end := (mid + bdir * rng.randf_range(1.0, 2.5)).clamp(bounds.position, bounds.end)
		draw_line(start + Vector2(0.4, 0.4), mid + Vector2(0.4, 0.4), lip, 0.3)
		draw_polyline(PackedVector2Array([start, mid, end]), gap, maxf(0.25, width * 0.45))


func _draw_chapel_floor() -> void:
	if map.map_type == "foundry":
		_draw_factorium_floor()
		return
	var ch := map.chapel
	var r := Rect2(Vector2(ch.position * C), Vector2(ch.size * C))
	var area := _cell_area()
	for y in range(maxi(ch.position.y, area.position.y) * 2, mini(ch.end.y, area.end.y) * 2):
		for x in range(maxi(ch.position.x, area.position.x) * 2, mini(ch.end.x, area.end.x) * 2):
			var c := Vector2i(x / 2, y / 2)
			if map.get_t(c) != T.FLOOR and not map.is_wall(map.get_t(c)):
				continue
			# pale and dark marble, chequered, dulled by dust and years of feet
			var light := (x / 2 + y / 2) % 2 == 0
			var col := Color(0.335, 0.32, 0.295) if light else Color(0.235, 0.228, 0.215)
			col = col.lightened((_h(x, y, 21) - 0.5) * 0.09)
			_slab(Rect2(Vector2(x, y) * (C * 0.5), Vector2(C, C) * 0.5), col, 0.5 + _h(x, y, 22) * 0.25, x, y, 0.9)
	if relief:
		return
	for k in 40:
		_stain(r.position + Vector2(_h(k, 1, 27), _h(k, 2, 27)) * r.size, 14.0 + _h(k, 3, 27) * 26.0,
				Color(0.2, 0.18, 0.15, 0.4) if k % 3 != 0 else Color(0.05, 0.045, 0.04, 0.4), k, 5)
	# what's left of a red runner down the nave: threadbare, faded in the middle, torn
	var cy := r.get_center().y
	var run := Rect2(r.position.x + C * 1.5, cy - C * 1.2, r.size.x - C * 5, C * 2.4)
	var x := run.position.x
	while x < run.end.x:
		var n := int(x / 4.0)
		var top := run.position.y + _h(n, 1, 28) * 1.6
		var bottom := run.end.y - _h(n, 2, 28) * 1.6
		if _h(n / 5, 3, 28) > 0.1:
			var shade := 0.96 + _h(n, 4, 28) * 0.08
			draw_rect(Rect2(x, top, 4.05, bottom - top), Color(0.2 * shade, 0.075 * shade, 0.062 * shade, 0.94))
			for edge in [top + 2.0, bottom - 3.0]:
				draw_rect(Rect2(x, edge, 4.05, 1.0), Color(0.36, 0.28, 0.15, 0.25 + _h(n, 5, 28) * 0.45))
		_grain(Rect2(x, run.position.y, 4.0, run.size.y), n, 28, 1.0)
		x += 4.0
	for k in 16:
		_stain(run.position + Vector2(_h(k, 5, 25), 0.3 + _h(k, 6, 25) * 0.4) * run.size, 8.0 + _h(k, 7, 25) * 12.0, Color(0.24, 0.2, 0.17, 0.5), k, 9)
	# a sunburst in tarnished gold thread, worked into the runner (inside its borders), some of it worn away
	var c := r.get_center() + Vector2(-C * 2, 0)
	for i in 14:
		var a := i * TAU / 14.0
		var reach := 15.0 if i % 2 == 0 else 10.5
		if _h(i, 7, 25) < 0.15:
			reach *= 0.5
		var side := Vector2.from_angle(a).orthogonal() * 1.1
		_poly(PackedVector2Array([c + Vector2.from_angle(a) * 5.5 + side, c + Vector2.from_angle(a) * reach, c + Vector2.from_angle(a) * 5.5 - side]),
				Color(0.42, 0.34, 0.19, 0.85).darkened(_h(i, 8, 25) * 0.3))
	draw_arc(c, 5.0, 0, TAU, 28, Color(0.4, 0.32, 0.18, 0.9), 1.1)
	draw_arc(c, 2.8, 0, TAU, 20, Color(0.36, 0.29, 0.17, 0.8), 0.8)
	_stain(c, 12.0, Color(0.1, 0.085, 0.07, 0.5), 3, 3)
	# shattered stained glass near the walls
	_seed(ch.position.x, ch.position.y, 26)
	for k in 70:
		var edge := rng.randi() % 4
		var p := Vector2()
		match edge:
			0:
				p = Vector2(rng.randf_range(r.position.x, r.end.x), r.position.y + C + rng.randf() * 10)
			1:
				p = Vector2(rng.randf_range(r.position.x, r.end.x), r.end.y - C - rng.randf() * 10)
			2:
				p = Vector2(r.position.x + C + rng.randf() * 10, rng.randf_range(r.position.y, r.end.y))
			_:
				p = Vector2(r.end.x - C - rng.randf() * 10, rng.randf_range(r.position.y, r.end.y))
		var glass: Color = GLASS[rng.randi() % 4]
		var pts := PackedVector2Array([p, p + Vector2(rng.randf_range(0.8, 1.9), rng.randf_range(-0.6, 0.6)),
				p + Vector2(rng.randf_range(-0.5, 1), rng.randf_range(0.8, 1.7))])
		draw_colored_polygon(pts, Color(glass, 0.8))


const GLASS := [Color(0.42, 0.13, 0.1), Color(0.14, 0.22, 0.36), Color(0.44, 0.36, 0.15), Color(0.15, 0.3, 0.2)]


## The Prime Factorium's floor: iron deck plates, scuffed and rusting, a hazard-striped lane down the
## hall with the great drive-wheel inlaid at its crossing, oil spills, and smashed lamp glass.
func _draw_factorium_floor() -> void:
	var ch := map.chapel
	var r := Rect2(Vector2(ch.position * C), Vector2(ch.size * C))
	var area := _cell_area()
	for y in range(maxi(ch.position.y, area.position.y), mini(ch.end.y, area.end.y)):
		for x in range(maxi(ch.position.x, area.position.x), mini(ch.end.x, area.end.x)):
			var c := Vector2i(x, y)
			if map.get_t(c) != T.FLOOR and not map.is_wall(map.get_t(c)) and map.get_t(c) != T.LOW:
				continue
			var tr := Rect2(Vector2(c) * C, Vector2(C, C))
			var shade := 0.235 + (_h(x, y, 121) - 0.5) * 0.05
			var col := Color(shade, shade * 0.985, shade * 0.96)
			_slab(tr, col, 0.5 + _h(x, y, 122) * 0.3, x, y, 1.0)
			if relief:
				continue
			for k in 16:  # raised lozenges, worn flat where men walked
				var p := tr.position + Vector2(2 + (k % 4) * 4, 2 + (k / 4) * 4)
				var d := Vector2(1.1, 0.7) if (k + k / 4) % 2 == 0 else Vector2(1.1, -0.7)
				draw_line(p - d, p + d, col.lightened(0.05 + _h(x * 4 + k, y, 123) * 0.09), 0.6)
			for k in 4:  # bolts at the plate corners
				draw_rect(Rect2(tr.position + Vector2(1 + (k % 2) * (C - 3), 1 + (k / 2) * (C - 3)), Vector2(1, 1)), col.darkened(0.45))
			if _h(x, y, 124) < 0.35:
				_stain(tr.get_center(), 8.0 + _h(x, y, 125) * 8.0, Color(0.22, 0.125, 0.07, 0.4), x, y)  # rust
	if relief:
		return
	var o := Vector2(ch.position * C)
	# hazard-striped edges along the main aisle of the machine hall
	var lane := Rect2(o.x + 10 * C, o.y + 11 * C, 18 * C, 2 * C)
	for edge in [lane.position.y, lane.end.y - 3.0]:
		var x := lane.position.x
		var k := 0
		while x < lane.end.x:
			var worn := _h(k, int(edge), 128) * 0.6 + _h(k / 6, int(edge), 129) * 0.5
			var col: Color = Color(0.44, 0.36, 0.15) if k % 2 == 0 else Color(0.08, 0.077, 0.07)
			draw_colored_polygon(PackedVector2Array([Vector2(x, edge), Vector2(x + 5, edge), Vector2(x + 8, edge + 3), Vector2(x + 3, edge + 3)]), Color(col, clampf(worn, 0.08, 0.8)))
			x += 5.0
			k += 1
	# the engine room's floor: a painted safety line round where the engine stands
	var line := Rect2(o + Vector2(2, 6) * C, Vector2(7, 8) * C)
	_worn_line(line.position, Vector2(line.end.x, line.position.y))
	_worn_line(Vector2(line.position.x, line.end.y), line.end)
	_worn_line(line.position, Vector2(line.position.x, line.end.y))
	_worn_line(Vector2(line.end.x, line.position.y), line.end)
	# the great drive-wheel inlaid in brass in the aisle
	_sprite("emblem", lane.get_center() + Vector2(C * 1.5, 0), 0.2, Vector2.ONE * 1.6, Color(0.9, 0.88, 0.84, 0.62))
	# oil spills and smashed lamp glass
	_seed(ch.position.x, ch.position.y, 126)
	for k in 16:
		var p := Vector2(rng.randf_range(r.position.x + C, r.end.x - C), rng.randf_range(r.position.y + C, r.end.y - C))
		_stain(p, rng.randf_range(8, 22), Color(0.025, 0.022, 0.02, 0.75), k, 7)
	for k in 40:
		var p := Vector2(rng.randf_range(r.position.x + C, r.end.x - C), r.position.y + C + rng.randf() * 8) if k % 2 == 0 \
				else Vector2(rng.randf_range(r.position.x + C, r.end.x - C), r.end.y - C - rng.randf() * 8)
		draw_colored_polygon(PackedVector2Array([p, p + Vector2(1.4, 0.4), p + Vector2(0.4, 1.2)]), Color(0.5, 0.49, 0.42, 0.7))


## Blast damage on a surface: layered soot that is heaviest at the centre, scorch
## streaks thrown outwards, and pits from shrapnel with a pale broken rim.
## Everything is clipped to the surface outline.
func _soot(outline: PackedVector2Array, centre: Vector2, amount: int, seed_v: int) -> void:
	if relief:
		return
	_seed(seed_v, amount, 101)
	var focus := centre + Vector2(rng.randf_range(-5, 5), rng.randf_range(-5, 5))
	for k in 2 + amount:
		var blob := _blob(focus + Vector2(rng.randf_range(-4, 4), rng.randf_range(-4, 4)),
				rng.randf_range(4, 9) * (0.7 + amount * 0.25), rng.randf_range(0.6, 1.0), 0.6, seed_v + k * 13)
		for piece in Geometry2D.intersect_polygons(blob, outline):
			_poly(piece, Color(0.03, 0.025, 0.02, 0.17 + 0.07 * amount))
	for k in 5 + amount * 4:
		var a := rng.randf() * TAU
		var p0 := focus + Vector2.from_angle(a) * rng.randf_range(1, 4)
		var p1 := focus + Vector2.from_angle(a + rng.randf_range(-0.2, 0.2)) * rng.randf_range(6, 14)
		var seg := Geometry2D.clip_polyline_with_polygon(PackedVector2Array([p0, p1]), outline)
		for line in seg:
			draw_polyline(line, Color(0.03, 0.02, 0.02, 0.3), rng.randf_range(0.5, 1.2))
	for k in 6 + amount * 9:
		var p := focus + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(1, 11)
		if Geometry2D.is_point_in_polygon(p, outline):
			var rr := rng.randf_range(0.3, 0.8)
			draw_circle(p + Vector2(-0.3, -0.3), rr + 0.3, Color(0.5, 0.48, 0.45, 0.25))
			draw_circle(p, rr, Color(0.06, 0.05, 0.05, 0.9))


## What colour a wall's rubble is against the grey it was modelled in.
func _rubble_tint(c: Vector2i) -> Color:
	var b := _wall_base(c)
	return Color(minf(b.r / 0.37, 1.25), minf(b.g / 0.355, 1.25), minf(b.b / 0.335, 1.25))


func _draw_rubble(c: Vector2i) -> void:
	var fell := map.fallen[c.y * BattleMap.W + c.x]
	if fell == 1:
		_draw_foundation(c)
		return
	if fell == 2:
		_draw_low_remains(c)
		return
	var turn := _h(c.x, c.y, 31) * TAU
	var tint := _rubble_tint(c).darkened(_h(c.x, c.y, 32) * 0.22)
	_sprite("rubble%d" % (int(_h(c.x, c.y, 33) * 6.0) % 6), map.center_of(c) + Vector2(_h(c.x, c.y, 34) - 0.5, _h(c.x, c.y, 35) - 0.5) * 6.0,
			turn, Vector2.ONE * (0.8 + _h(c.x, c.y, 36) * 0.3), tint)
	if _h(c.x, c.y, 37) < 0.3:
		_sprite("chunk%d" % (int(turn * 10.0) % 8), Vector2(c) * C + Vector2(_h(c.x, c.y, 38), _h(c.x, c.y, 39)) * C, turn * 3.0, Vector2.ONE * (0.7 + _h(c.x, c.y, 40) * 0.5), tint)


## What's left where a wall collapsed: a broken concrete footing still in line
## with the standing wall either side, slabs and twisted rebar thrown out to both sides.
func _draw_foundation(c: Vector2i) -> void:
	var o := Vector2(c) * C
	var wb := _wall_base(c)
	var linked := func(d: Vector2i) -> bool:
		var t := map.get_t(c + d)
		return map.is_wall(t) or _is_fallen(c + d)
	var horiz: bool = linked.call(Vector2i(-1, 0)) or linked.call(Vector2i(1, 0))
	var vert: bool = linked.call(Vector2i(0, -1)) or linked.call(Vector2i(0, 1))
	var across := Vector2(0, 1) if horiz and not vert else (Vector2(1, 0) if vert and not horiz else Vector2.ZERO)
	_slab(Rect2(o, Vector2(C, C)).grow(0.4), wb.darkened(0.42), 1.0, c.x, c.y, 1.0)
	if not relief and map.wall_hp[c.y * BattleMap.W + c.x] <= 0.0:
		_soot(PackedVector2Array([o, o + Vector2(C, 0), o + Vector2(C, C), o + Vector2(0, C)]), o + Vector2(8, 8), 2, c.x * 5 + c.y * 11)  # it was blown down, not just old
	var tint := _rubble_tint(c).darkened(0.08)
	_sprite("rubble%d" % (int(_h(c.x, c.y, 33) * 6.0) % 6), o + Vector2(8, 8), _h(c.x, c.y, 31) * TAU, Vector2.ONE * 0.82, tint)
	# slabs thrown out to both sides of the old wall line
	for k in 6:
		var side := (_h(c.x, c.y, 60 + k) - 0.5) * 32.0
		var along := _h(c.x, c.y, 70 + k) * C
		var p := o + Vector2(8, 8) + Vector2.from_angle(along) * absf(side) * 0.9
		if across != Vector2.ZERO:
			p = o + Vector2(8, 8) + across * side + across.orthogonal() * (along - 8.0)
		_sprite("chunk%d" % (int(_h(c.x, c.y, 80 + k) * 8.0) % 8), p, along * 9.0, Vector2.ONE * (0.6 + _h(c.x, c.y, 90 + k) * 0.6), tint)
	# reinforcing bars left standing out of the footing
	_seed(c.x, c.y, 75)
	for k in rng.randi_range(1, 3):
		var p := o + Vector2(rng.randf_range(3, 13), rng.randf_range(3, 13))
		_rebar(p, p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(4, 8))


func _rebar(a: Vector2, b: Vector2) -> void:
	var mid := a.lerp(b, 0.6) + (b - a).orthogonal().normalized() * 0.8
	var pts := PackedVector2Array([a, mid, b])
	if relief:
		draw_polyline(pts, Color(height(5.0), height(5.0), height(5.0)), 0.6)
	else:
		draw_polyline(pts, Color(0.2, 0.125, 0.085), 0.7)


# ---------------------------------------------------------------- low cover

func _low_kind(c: Vector2i) -> int:
	return map.low_kind[c.y * BattleMap.W + c.x]

func _low_linked(c: Vector2i, kind: int) -> bool:
	return map.get_t(c) == T.LOW and _low_kind(c) == kind or (kind == BattleMap.LowKind.STONE and map.is_wall(map.get_t(c)))

## Which way a line of low cover runs through c: true = left to right.
func _low_horizontal(c: Vector2i) -> bool:
	var k := _low_kind(c)
	var h := int(_low_linked(c + Vector2i(-1, 0), k)) + int(_low_linked(c + Vector2i(1, 0), k))
	var v := int(_low_linked(c + Vector2i(0, -1), k)) + int(_low_linked(c + Vector2i(0, 1), k))
	return h >= v

## The way a line of low cover runs through c: along a street-straight line, or at an
## angle where it only joins its neighbours corner to corner.
func _low_along(c: Vector2i) -> Vector2:
	var k := _low_kind(c)
	var h := int(_low_linked(c + Vector2i(-1, 0), k)) + int(_low_linked(c + Vector2i(1, 0), k))
	var v := int(_low_linked(c + Vector2i(0, -1), k)) + int(_low_linked(c + Vector2i(0, 1), k))
	if h + v > 0:
		return Vector2(1, 0) if h >= v else Vector2(0, 1)
	var d1 := int(_low_linked(c + Vector2i(1, 1), k)) + int(_low_linked(c + Vector2i(-1, -1), k))
	var d2 := int(_low_linked(c + Vector2i(1, -1), k)) + int(_low_linked(c + Vector2i(-1, 1), k))
	if d1 + d2 > 0:
		return Vector2(1, 1).normalized() if d1 >= d2 else Vector2(1, -1).normalized()
	return Vector2(1, 0)

func _draw_low(c: Vector2i) -> void:
	match _low_kind(c):
		BattleMap.LowKind.SANDBAGS:
			_draw_sandbags(c)
		BattleMap.LowKind.BARRICADE:
			_draw_barricade(c)
		BattleMap.LowKind.CRATES:
			_draw_crate_stack(c)
		BattleMap.LowKind.MACHINE:
			pass  # drawn whole, as a prop
		_:
			_draw_low_wall(c)


## Sandbags: a wall a full cell thick, two staggered rows of fat burlap bags with
## a third layer on top, some burst open when damaged.
func _draw_sandbags(c: Vector2i) -> void:
	var o := Vector2(c) * C
	var stage := map.wall_stage(c)
	var along := _low_along(c)
	var diag := absf(along.x) > 0.1 and absf(along.y) > 0.1
	var across := along.orthogonal()
	var mid := o + Vector2(8, 8)
	var layers := [[-3.5, 0.0, 0.0], [3.5, 0.0, 3.0], [0.0, -1.8, 1.5]]  # across offset, lift, stagger
	for li in layers.size():
		var L: Array = layers[li]
		for k in (4 if diag else 3):  # a diagonal run is longer across the cell: one more bag
			var t: float = k * 6.0 - (9.0 if diag else 6.0) + L[2]
			var a := c.x * 7 + k
			var b := c.y * 5 + li
			var p: Vector2 = mid + along * t + across * L[0] + Vector2(0, L[1]) + Vector2(_h(a, b, 115) - 0.5, _h(a, b, 116) - 0.5) * 1.3
			if stage > 0 and _h(a, b, 111) < 0.18 * stage:
				# burst open: a slump of sand
				_sprite("mound%d" % (k % 3), p, a, Vector2.ONE * 0.42, Color(1.35, 1.3, 1.2))
				continue
			var tint := Color.WHITE.darkened(_h(a, b, 112) * 0.28 + (0.0 if li == 2 else 0.1))
			var over := Vector2(-1.0 if _h(a, b, 113) < 0.5 else 1.0, 1.0)
			_sprite("bag%d" % (int(_h(a, b, 114) * 4.0) % 4), p, along.angle() + (_h(a, b, 117) - 0.5) * 0.35, over * (0.96 + _h(a, b, 118) * 0.14), tint, 0.0 if li < 2 else -2.2)
	if stage > 0:
		_soot(PackedVector2Array([o, o + Vector2(C, 0), o + Vector2(C, C), o + Vector2(0, C)]), mid, stage, c.x * 3 + c.y)


## A barricade: a rusted steel hedgehog with salvaged planks and sheet metal lashed to it.
func _draw_barricade(c: Vector2i) -> void:
	var o := Vector2(c) * C
	var stage := map.wall_stage(c)
	var along := _low_along(c)
	var long := 1.25 if absf(along.x) > 0.1 and absf(along.y) > 0.1 else 0.95
	var across := along.orthogonal()
	var mid := o + Vector2(8, 8)
	for k in 4:
		if stage > 0 and _h(c.x, c.y + k, 122) < 0.25 * stage:
			continue  # blown off
		var v := _h(c.x * 4 + k, c.y, 123)
		_sprite("plank%d" % (int(v * 4.0) % 4), mid + across * ((k - 1.5) * 3.0 + v - 0.5) + along * (v * 4.0 - 2.0),
				along.angle() + (_h(c.x * 4 + k, c.y, 124) - 0.5) * 0.28, Vector2(long, 1.0), Color.WHITE.darkened(v * 0.25))
	_sprite("hedgehog%d" % (int(_h(c.x, c.y, 125) * 2.0) % 2), mid + along * (_h(c.x, c.y, 126) * 5.0 - 2.5), _h(c.x, c.y, 127) * TAU, Vector2.ONE * 0.85)
	if stage > 0:
		_soot(PackedVector2Array([o, o + Vector2(C, 0), o + Vector2(C, C), o + Vector2(0, C)]), mid, stage, c.x * 5 + c.y)


## The jagged top of a wall crumbled to waist height, and whether its front face shows.
func _low_wall_shape(c: Vector2i) -> Dictionary:
	var o := Vector2(c) * C
	var top := o.y - LOW_H
	var pts := PackedVector2Array()
	var corners := [Vector2(o.x, top), Vector2(o.x + C, top), Vector2(o.x + C, top + C), Vector2(o.x, top + C)]
	var inward := [Vector2(0, 1), Vector2(-1, 0), Vector2(0, -1), Vector2(1, 0)]
	var open: Array[bool] = []
	for d in [Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)]:
		open.append(not (map.get_t(c + d) == T.LOW or map.is_wall(map.get_t(c + d))))
	for e in 4:
		# how far the edge is bitten in at each corner goes by the corner's place, so the next cell's joins on
		var a: Vector2 = corners[e]
		var b: Vector2 = corners[(e + 1) % 4]
		var before := (e + 3) % 4
		var bite := func(q: Vector2) -> float: return 0.4 + _h(int(q.x), int(q.y + LOW_H), 129) * 2.6
		pts.append(a + (inward[e] * bite.call(a) if open[e] else Vector2.ZERO) + (inward[before] * bite.call(a) if open[before] else Vector2.ZERO))
		if open[e]:
			for k in range(2, 5):
				var t := k / 6.0
				pts.append(a.lerp(b, t) + inward[e] * (lerpf(bite.call(a), bite.call(b), t) + (_h(c.x * 5 + e, c.y * 7 + k, 130) - 0.5) * 1.7))
	var under := map.get_t(c + Vector2i(0, 1))
	return {"top": pts, "open_below": not (under == T.LOW or map.is_wall(under))}


func _low_wall(c: Vector2i) -> void:
	var o := Vector2(c) * C
	var g := _low_wall_shape(c)
	var base := _wall_base(c).darkened(0.05)
	if g.open_below:
		var top := o.y - LOW_H
		var face := PackedVector2Array([Vector2(o.x, top + C), Vector2(o.x + C, top + C), Vector2(o.x + C, o.y + C), Vector2(o.x, o.y + C)])
		_poly(face, base.darkened(0.4))
		_tex_poly(face, c.x, c.y + 500, 1.0)
	_poly(g.top, base)
	_tex_poly(g.top, c.x / 4, c.y / 4, 1.0)
	var e: PackedVector2Array = g.top
	for i in e.size():  # the broken rim is paler, freshly bared
		draw_line(e[i], e[(i + 1) % e.size()], base.lightened(0.07), 0.5)


## A wall crumbled to waist height: the same concrete as the walls, but low,
## its top broken into an uneven line, with fallen pieces at its foot.
func _draw_low_wall(c: Vector2i) -> void:
	_low_wall(c)
	var o := Vector2(c) * C
	var tint := _rubble_tint(c).darkened(0.1)
	for k in 3:
		var v := _h(c.x, c.y, 131 + k)
		var foot := o + Vector2(_h(c.x, c.y, 135 + k) * C, C + v * 3.0 if k < 2 else 4.0 + v * 6.0)
		_sprite("chunk%d" % (int(v * 80.0) % 8), foot, v * 30.0, Vector2.ONE * (0.45 + v * 0.4), tint)
	if _h(c.x, c.y, 139) < 0.3:
		_seed(c.x, c.y, 132)
		_rebar(o + Vector2(rng.randf_range(3, 13), rng.randf_range(3, 10) - LOW_H), o + Vector2(rng.randf_range(3, 13), rng.randf_range(-3, 1) - LOW_H))
	var stage := map.wall_stage(c)
	if stage > 0:
		_soot(_low_wall_shape(c).top, o + Vector2(8, 8 - LOW_H), stage, c.x * 7 + c.y)


## What's left once low cover is destroyed.
func _draw_low_remains(c: Vector2i) -> void:
	var o := Vector2(c) * C
	var bit := func(k: int) -> Vector2: return o + Vector2(2.0 + _h(c.x, c.y, 140 + k) * 12.0, 2.0 + _h(c.x, c.y, 150 + k) * 12.0)
	match _low_kind(c):
		BattleMap.LowKind.SANDBAGS:
			for k in 3:
				_sprite("mound%d" % k, bit.call(k), k * 2.0 + c.x, Vector2.ONE * 0.6, Color(1.3, 1.25, 1.15))
			for k in 3:
				_sprite("bag%d" % (k + 1), bit.call(k + 3), _h(c.x, c.y, 160 + k) * TAU, Vector2(0.95, 0.8), Color(0.72, 0.7, 0.66))
		BattleMap.LowKind.CRATES, BattleMap.LowKind.BARRICADE:
			for k in 7:  # smashed planks
				var v := _h(c.x, c.y, 160 + k)
				_sprite("plank%d" % (int(v * 40.0) % 4), bit.call(k), v * 50.0, Vector2(0.25 + v * 0.35, 0.75), Color(0.8, 0.77, 0.74))
			_seed(c.x, c.y, 140)
			_rebar(o + Vector2(4, 8), o + Vector2(12, 5))
		_:
			_sprite("rubble%d" % (int(_h(c.x, c.y, 33) * 6.0) % 6), o + Vector2(8, 8), _h(c.x, c.y, 31) * TAU, Vector2.ONE * 0.75, _rubble_tint(c).darkened(0.15))
	_soot(PackedVector2Array([o, o + Vector2(C, 0), o + Vector2(C, C), o + Vector2(0, C)]), o + Vector2(8, 8), 1, c.x * 11 + c.y)


func _wall_base(c: Vector2i) -> Color:
	if map.chapel.grow(1).has_point(c):
		if map.map_type == "foundry":
			return Color(0.31, 0.25, 0.22)  # the factorium: soot-dark brick and iron
		return Color(0.42, 0.405, 0.375)  # pale, older ferrocrete
	if map.is_bunker(c):
		return Color(0.3, 0.3, 0.27)  # dark, heavy military concrete
	# each building was cast from its own batch of concrete
	for i in map.buildings.size():
		if map.buildings[i].grow(1).has_point(c):
			var v := _h(i, 0, 41)
			return Color(0.355, 0.345, 0.325).lerp(Color(0.34, 0.31, 0.275), v)
	return Color(0.35, 0.34, 0.32)

func _is_fallen(c: Vector2i) -> bool:
	return map.in_bounds(c) and not map.is_wall(map.get_t(c)) and map.fallen[c.y * BattleMap.W + c.x] == 1

## Points along one edge of a wall's top, from a towards b (b not included).
## Next to a collapse the edge is torn into a jagged line bitten into the slab.
func _edge(c: Vector2i, a: Vector2, b: Vector2, inward: Vector2, torn: bool, salt: int) -> PackedVector2Array:
	var out := PackedVector2Array([a])
	if not torn:
		return out
	var n := 7
	for k in range(1, n):
		var t := float(k) / n
		var depth := (0.8 + _h(c.x * 3 + salt, c.y * 3 + k, 51) * 6.0) * pow(sin(PI * t), 2.0)  # shallow at corners so edges never cross
		out.append(a.lerp(b, t) + inward * depth)
	return out

## The shape of a wall cell as drawn: the outline of its raised top (torn where
## the wall next to it fell), its four edges, and the front face hanging below it
## (empty when another wall stands in front). Shared by the colour and height passes.
func _wall_geom(c: Vector2i) -> Dictionary:
	var stage := map.wall_stage(c)
	var h := WALL_H * (0.5 if stage == 2 else 1.0)
	var o := Vector2(c) * C
	var top_y := o.y - h
	var tl := Vector2(o.x, top_y)
	var tr := Vector2(o.x + C, top_y)
	var br := Vector2(o.x + C, top_y + C)
	var bl := Vector2(o.x, top_y + C)
	var e_top := _edge(c, tl, tr, Vector2(0, 1), _is_fallen(c + Vector2i(0, -1)), 0)
	var e_right := _edge(c, tr, br, Vector2(-1, 0), _is_fallen(c + Vector2i(1, 0)), 1)
	var e_bottom := _edge(c, br, bl, Vector2(0, -1), _is_fallen(c + Vector2i(0, 1)), 2)
	var e_left := _edge(c, bl, tl, Vector2(1, 0), _is_fallen(c + Vector2i(-1, 0)), 3)
	var poly := PackedVector2Array()
	for e in [e_top, e_right, e_bottom, e_left]:
		poly.append_array(e)
	var face := PackedVector2Array()
	var chain := PackedVector2Array()
	if not map.is_wall(map.get_t(c + Vector2i(0, 1))):
		chain = PackedVector2Array(e_bottom)
		chain.append(bl)
		for q in chain:
			face.append(q)
		for i in range(chain.size() - 1, -1, -1):
			face.append(chain[i] + Vector2(0, h))
	return {"poly": poly, "face": face, "chain": chain, "h": h, "edges": [e_top, e_right, e_bottom, e_left]}

func _draw_wall(c: Vector2i) -> void:
	var stage := map.wall_stage(c)
	var h := WALL_H * (0.5 if stage == 2 else 1.0)
	var o := Vector2(c) * C
	var base := _wall_base(c)
	var below := map.is_wall(map.get_t(c + Vector2i(0, 1)))
	var above := map.is_wall(map.get_t(c + Vector2i(0, -1)))
	var left := map.is_wall(map.get_t(c + Vector2i(-1, 0)))
	var right := map.is_wall(map.get_t(c + Vector2i(1, 0)))
	var fu := _is_fallen(c + Vector2i(0, -1))
	var fr := _is_fallen(c + Vector2i(1, 0))
	var fd := _is_fallen(c + Vector2i(0, 1))
	var fl := _is_fallen(c + Vector2i(-1, 0))
	var top_y := o.y - h
	var bl := Vector2(o.x, top_y + C)
	var tl := Vector2(o.x, top_y)
	var tr := Vector2(o.x + C, top_y)
	var br := Vector2(o.x + C, top_y + C)
	var geom := _wall_geom(c)
	var poly: PackedVector2Array = geom.poly
	var e_top: PackedVector2Array = geom.edges[0]
	var e_right: PackedVector2Array = geom.edges[1]
	var e_bottom: PackedVector2Array = geom.edges[2]
	var e_left: PackedVector2Array = geom.edges[3]
	# the front face, hanging below the bottom edge of the top
	if not below:
		var face: PackedVector2Array = geom.face
		var fcol := base.darkened(0.38)
		_poly(face, fcol)
		_tex_poly(face, c.x, c.y + 1000, 0.9)
		# rain streaks and formwork tie holes
		_seed(c.x, c.y, 47)
		for k in 3:
			var x := o.x + rng.randf_range(1, C - 1)
			draw_line(Vector2(x, top_y + C), Vector2(x, top_y + C + h * rng.randf_range(0.5, 1.0)), Color(0.05, 0.05, 0.05, 0.25), rng.randf_range(0.6, 1.4))
		if c.x % 2 == 0 and not fl and not fr:
			draw_circle(Vector2(o.x + 4, top_y + C + h * 0.5), 0.5, Color(0.08, 0.08, 0.08))
			draw_circle(Vector2(o.x + 12, top_y + C + h * 0.5), 0.5, Color(0.08, 0.08, 0.08))
	# the top of the slab
	_poly(poly, base)
	_tex_poly(poly, c.x / 4, c.y / 4, 1.0)
	_seed(c.x, c.y, 46)
	# mottling: damp patches and paler, sun-bleached ones
	for k in 3:
		var p := o + Vector2(rng.randf_range(0, C), rng.randf_range(0, C) - h)
		var dark := rng.randf() < 0.6
		var blob := _blob(p, rng.randf_range(3, 7), rng.randf_range(0.6, 1.0), 0.5, c.x * 17 + c.y * 3 + k)
		var clip := Geometry2D.intersect_polygons(blob, poly)
		for piece in clip:
			_poly(piece, Color(0.05, 0.05, 0.04, 0.16) if dark else Color(1, 1, 0.95, 0.03))
	for k in 14:
		var p := o + Vector2(rng.randf_range(1, C - 1), rng.randf_range(1, C - 1) - h)
		if Geometry2D.is_point_in_polygon(p, poly):
			draw_circle(p, rng.randf_range(0.2, 0.5), base.darkened(0.3) if rng.randf() < 0.6 else base.lightened(0.15))  # aggregate
	if rng.randf() < 0.35:
		var p := o + Vector2(rng.randf_range(3, 13), rng.randf_range(3, 13) - h)
		draw_colored_polygon(_blob(p, rng.randf_range(2, 5), 0.8, 0.5, c.x * 5 + c.y), Color(0.08, 0.08, 0.06, 0.18))  # weathering
	# panel joints where the formwork met
	var runs_x := left or right or fl or fr
	var runs_y := above or below or fu or fd
	if runs_x and not runs_y and c.x % 3 == 0 and not fl:
		draw_line(tl + Vector2(0, 1), bl - Vector2(0, 1), base.darkened(0.35), 0.6)
		draw_line(tl + Vector2(0.6, 1), bl + Vector2(0.6, -1), base.lightened(0.06), 0.4)
	elif runs_y and not runs_x and c.y % 3 == 0 and not fu:
		draw_line(tl + Vector2(1, 0), tr - Vector2(1, 0), base.darkened(0.35), 0.6)
		draw_line(tl + Vector2(1, 0.6), tr + Vector2(-1, 0.6), base.lightened(0.06), 0.4)
	# edges: lit where the wall ends cleanly, dark and broken where it was torn off
	if not above and not fu:
		draw_line(tl, tr, base.lightened(0.1), 0.6)
	if not left and not fl:
		draw_line(tl, bl, base.lightened(0.08), 0.6)
	if not right and not fr:
		draw_line(tr, br, base.darkened(0.3), 0.7)
	for torn in [[fu, e_top], [fr, e_right], [fd, e_bottom], [fl, e_left]]:
		if not torn[0]:
			continue
		var e: PackedVector2Array = torn[1]
		for i in range(1, e.size() - 1):
			draw_line(e[i], e[i + 1], base.darkened(0.55), 0.8)
		# reinforcing bars sticking out of the break
		_seed(c.x, c.y, 48 + e.size())
		for k in 2:
			var q := e[rng.randi_range(1, e.size() - 1)]
			var out := (q - (o + Vector2(8, 8 - h))).normalized()
			_rebar(q - out * 1.5, q + out * rng.randf_range(2.5, 5.5) + out.orthogonal() * rng.randf_range(-1.5, 1.5))
	# damage: soot, shrapnel pitting, chunks blown out showing the rebar inside, and cracks
	if stage > 0:
		_soot(poly, o + Vector2(8, 8 - h), stage, c.x * 7 + c.y)
		_seed(c.x, c.y, 45)
		for n in stage * 2:
			var p := o + Vector2(rng.randf_range(3, 13), rng.randf_range(3, 13) - h)
			var hole := _blob(p, rng.randf_range(1.5, 3.2) * stage, 0.8, 0.6, c.x * 11 + c.y + n)
			_poly(hole, base.darkened(0.6))
			draw_line(p + Vector2(-2.5, -0.8), p + Vector2(2.5, 0.8), Color(0.2, 0.125, 0.085), 0.5)
		var top := Rect2(o.x, top_y, C, C)
		for n in stage + 1:
			var p := top.position + Vector2(rng.randf() * C, rng.randf() * C)
			var q := p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(6, 12)
			_crack(p, q, top, rng.randf_range(0.7, 1.1), base)
		_poly(poly, Color(0.05, 0.04, 0.03, 0.12 * stage))  # soot


## The opening in a window's wall: it runs across the wall's thickness (a bunker's firing slit: long and
## narrow, joined up with the next).
func _window_gap(c: Vector2i) -> Rect2:
	var o := Vector2(c) * C - Vector2(0, WALL_H * (0.5 if map.wall_stage(c) == 2 else 1.0))
	var horiz := map.is_wall(map.get_t(c + Vector2i(-1, 0))) or map.is_wall(map.get_t(c + Vector2i(1, 0)))
	if map.is_bunker(c):
		return Rect2(o + Vector2(0, 6), Vector2(C, 3.5)) if horiz else Rect2(o + Vector2(6, 0), Vector2(3.5, C))
	return Rect2(o + Vector2(3, 5), Vector2(10, 6)) if horiz else Rect2(o + Vector2(5, 3), Vector2(6, 10))


## A window: a gap through the wall's top, with a stone sill, a broken bar or two, or what's
## left of the chapel's glass.
func _draw_window(c: Vector2i) -> void:
	var base := _wall_base(c)
	var gap := _window_gap(c)
	draw_rect(gap.grow(1.0), base.darkened(0.4))
	draw_rect(gap, Color(0.05, 0.048, 0.046))
	if map.is_bunker(c):
		return
	var horiz := gap.size.x > gap.size.y
	var sill := Rect2(gap.position + Vector2(0, gap.size.y - 1.4), Vector2(gap.size.x, 1.4)) if horiz \
			else Rect2(gap.position + Vector2(gap.size.x - 1.4, 0), Vector2(1.4, gap.size.y))
	draw_rect(sill, base.darkened(0.1))
	_seed(c.x, c.y, 160)
	if map.chapel.grow(1).has_point(c) and map.map_type != "foundry":
		for k in 4:
			var p := gap.position + Vector2(rng.randf() * gap.size.x, rng.randf() * gap.size.y)
			draw_colored_polygon(PackedVector2Array([p, p + Vector2(1.4, 0.4), p + Vector2(0.5, 1.3)]), Color(GLASS[rng.randi() % 3], 0.8))
	elif horiz:
		for k in 2:
			var x := gap.position.x + gap.size.x * (0.33 + 0.33 * k)
			draw_line(Vector2(x, gap.position.y), Vector2(x, gap.end.y - rng.randf() * 3), Color(0.2, 0.15, 0.12), 0.7)


## An old wreck: one of the vehicles' own burnt-out pictures, its turret slewed round, in a litter of scrap.
func _draw_wreck(rect: Rect2i, horiz: bool) -> void:
	var rr := Rect2(Vector2(rect.position * C), Vector2(rect.size * C))
	var a := rect.position.x
	var b := rect.position.y
	for k in 7:
		var p := rr.position + Vector2(_h(a, k, 51), _h(b, k, 52)) * rr.size
		_sprite("pebbles%d" % (k % 4), p, k * 2.0, Vector2.ONE * 1.2, Color(0.5, 0.42, 0.36))
	var turn := (0.0 if horiz else PI * 0.5) + (PI if _h(a, b, 53) < 0.5 else 0.0) + (_h(a, b, 54) - 0.5) * 0.12
	_sprite("wreck_vigil" if _h(a, b, 55) < 0.6 else "wreck_verdict", rr.get_center(), turn, Vector2(1.22, 1.22), Color(1.25, 1.15, 1.08))


# ---------------------------------------------------------------- a lived-in town

const WOOD := Color(0.29, 0.225, 0.155)
const DARK_WOOD := Color(0.185, 0.14, 0.1)


## Which way the nearest wall lies from c (for furniture standing against it), or ZERO.
func _wall_dir(c: Vector2i) -> Vector2i:
	for d in [Vector2i(0, -1), Vector2i(-1, 0), Vector2i(1, 0), Vector2i(0, 1)]:
		if map.is_wall(map.get_t(c + d)):
			return d
	return Vector2i.ZERO


## One cell of a building's insides: furniture against the walls and in the rooms, by what
## the building was. Purely scenery.
func _draw_furnishing(c: Vector2i, bi: int, kind: String) -> void:
	var roll := _h(c.x, c.y, 300 + bi)
	var pick := _h(c.x, c.y, 301)
	var m := Vector2(c) * C + Vector2(8, 8)
	var wd := _wall_dir(c)
	var by_wall := wd != Vector2i.ZERO
	var at := m + (Vector2(_h(c.x, c.y, 302) - 0.5, _h(c.x, c.y, 303) - 0.5) * 5.0 if not by_wall else Vector2.ZERO)
	var tilt := (_h(c.x, c.y, 304) - 0.5) * 0.7
	var set_by := Vector2(wd).angle() + PI * 0.5 + tilt * 0.12  # its back to the wall
	var back := m + Vector2(wd) * 4.0
	var tint := Color.WHITE.darkened(_h(c.x, c.y, 305) * 0.25)
	match kind:
		"home":
			if roll > 0.3:
				return
			if by_wall:
				if pick < 0.4:  # the bed's head at the wall
					_sprite("bed", m - Vector2(wd) * 0.5, Vector2(wd).angle() + PI + tilt * 0.1, Vector2.ONE, tint)
				elif pick < 0.7:
					_sprite("dresser", back, set_by, Vector2.ONE, tint)
				else:
					_stain(back, 9, Color(0.05, 0.045, 0.04, 0.5), c.x, c.y)
					_sprite("stove", back, set_by, Vector2.ONE, tint)
			elif pick < 0.55:
				_table_set(c, at, 1, tint)
			else:
				_sprite("rug%d" % (int(pick * 20.0) % 2), at, tilt, Vector2.ONE, tint)
		"shop":
			if roll > 0.42:
				return
			if by_wall:
				_sprite("shelf%d" % (int(pick * 20.0) % 2), back, set_by, Vector2.ONE, tint)
			elif pick < 0.4:
				_sprite("counter", at, tilt * 0.3, Vector2.ONE, tint)
			else:
				_crates(c, at, 2)
		"tavern":
			if by_wall:
				if roll < 0.3:
					_sprite("counter" if pick < 0.5 else "shelf1", back, set_by, Vector2.ONE, tint)
				elif roll < 0.42:
					_sprite("barrel3", back, pick * 9.0, Vector2.ONE, tint)
			elif posmod(c.x + c.y * 2, 3) == 0 and roll < 0.75:
				_table_set(c, at, 0, tint)
		"office":
			if roll > 0.3:
				return
			if by_wall and pick < 0.55:
				_sprite("cabinet", back, set_by, Vector2.ONE, tint)
			else:
				_sprite("desk", at, tilt * 0.4 + (PI if pick < 0.75 else 0.0), Vector2.ONE, tint)
				_sprite("chair", at + Vector2(1, 7).rotated(tilt), PI * 0.5 + tilt * 2.0, Vector2.ONE, tint)
				if not relief:
					for k in 4:  # papers strewn about
						draw_set_transform(m + Vector2(_h(c.x, k, 307) * 24 - 12, _h(k, c.y, 308) * 24 - 12), _h(c.x + k, c.y, 309) * TAU, Vector2.ONE)
						draw_rect(Rect2(-1.2, -0.8, 2.4, 1.6), Color(0.44, 0.42, 0.36, 0.85))
					draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
		"bunker":
			if roll < 0.35:
				_sprite("ammo", at, tilt * 2.0, Vector2.ONE, tint)
			elif roll < 0.55:
				_sprite("bench", at, tilt * 0.4, Vector2.ONE, tint)
			elif roll < 0.65:
				_sprite("crate3", at, tilt, Vector2.ONE * 0.8, tint)
		"warehouse":
			if roll < 0.18:
				_sprite("pallet", at, tilt * 0.6, Vector2.ONE, tint)
				if pick < 0.5:
					_crates(c, at, 2)
			elif roll < 0.34:
				_stain(m, 12.0, Color(0.03, 0.027, 0.024, 0.6), c.x, c.y)
		"industry":
			if roll > 0.42:
				if roll < 0.65:
					_stain(m + Vector2(pick * 6 - 3, roll * 6 - 3), 8.0 + pick * 10.0, Color(0.03, 0.027, 0.024, 0.65), c.x, c.y)
				return
			if by_wall and pick < 0.45:
				_sprite("machine", m + Vector2(wd) * 1.5, set_by, Vector2.ONE, tint)
			elif by_wall:
				_sprite("pipes", back, Vector2(wd).angle() + PI * 0.5, Vector2.ONE, tint)
			else:
				_crates(c, at, 3)


## A table with chairs pulled up to it, some knocked aside.
func _table_set(c: Vector2i, at: Vector2, k: int, tint: Color) -> void:
	for i in 4:
		var v := _h(c.x * 4 + i, c.y, 320)
		if v < 0.2:
			continue
		var a := i * PI * 0.5 + v * 0.8
		_sprite("chair", at + Vector2.from_angle(a) * (6.5 + v * 2.0), a + PI + (1.4 if v > 0.8 else (v - 0.5) * 0.8) + PI, Vector2.ONE, tint.darkened(v * 0.2))
	_sprite("table%d" % k, at, _h(c.x, c.y, 321) * 0.6, Vector2.ONE, tint)


## A few crates and barrels standing about together.
func _crates(c: Vector2i, at: Vector2, n: int) -> void:
	var a0 := _h(c.x, c.y, 330) * TAU
	for k in n:
		var v := _h(c.x * 3 + k, c.y, 331)
		var p := at + Vector2.from_angle(a0 + k * TAU / n) * (4.4 if n > 1 else 0.0)
		var tint := Color.WHITE.darkened(_h(c.x * 3 + k, c.y, 332) * 0.3)
		if v < 0.4:
			_sprite("barrel%d" % (int(v * 100.0) % 4), p, v * 40.0, Vector2.ONE * 0.95, tint)
		else:
			_sprite("crate%d" % (int(v * 100.0) % 4), p, a0 * 0.1 + (v - 0.7) * 1.2, Vector2.ONE * (0.75 + v * 0.2), tint)


## Outside the buildings: awnings over shop and tavern fronts, washing strung up
## behind homes, barrels and crates in the yards of the works.
func _draw_exteriors(area: Rect2i) -> void:
	for bi in range(0 if map.map_type == "ridge" else 1, map.buildings.size()):
		if bi >= map.building_kind.size():
			break
		var r: Rect2i = map.buildings[bi]
		if not r.grow(4).intersects(area):
			continue
		var kind: String = map.building_kind[bi]
		var front: int = map.building_front[bi]
		var dirs := [Vector2i(0, -1), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(1, 0)]
		var along := Vector2i(1, 0) if front < 2 else Vector2i(0, 1)
		var start := Vector2i(r.position.x, r.position.y - 1) if front == 0 else (Vector2i(r.position.x, r.end.y) if front == 1 \
				else (Vector2i(r.position.x - 1, r.position.y) if front == 2 else Vector2i(r.end.x, r.position.y)))
		var length := r.size.x if front < 2 else r.size.y
		if kind == "shop" or kind == "tavern":
			var metal := _h(bi, 2, 330) < 0.35
			var canvas: Color = [Color(0.25, 0.195, 0.165), Color(0.21, 0.215, 0.175), Color(0.25, 0.24, 0.215), Color(0.2, 0.195, 0.2)][int(_h(bi, 0, 330) * 4.0) % 4]
			for k in range(2, length - 2):
				var c: Vector2i = start + along * k
				if area.has_point(c) and map.get_t(c) == T.OPEN and _h(c.x, c.y, 331) >= 0.12:
					_draw_awning(c, Vector2(dirs[front]), metal, canvas)
		elif kind == "home":
			# a washing line in the yard behind
			var back_side: int = [1, 0, 3, 2][front]
			var bstart := Vector2i(r.position.x, r.position.y - 2) if back_side == 0 else (Vector2i(r.position.x, r.end.y + 1) if back_side == 1 \
					else (Vector2i(r.position.x - 2, r.position.y) if back_side == 2 else Vector2i(r.end.x + 1, r.position.y)))
			var k0 := 1 + int(_h(bi, 1, 332) * 3)
			var n := 4
			var a: Vector2i = bstart + along * k0
			var b: Vector2i = a + along * n
			var ok := true
			for k in n + 1:
				var t := map.get_t(a + along * k)
				if t != T.OPEN and t != T.RUBBLE:
					ok = false
			if not ok or not Rect2i(a.min(b), (b - a).abs() + Vector2i.ONE).intersects(area):
				continue
			_draw_washing(bi, map.center_of(a), map.center_of(b), along.x > 0)
		elif kind == "bunker":
			# sloping concrete buttresses braced against the side walls, two to a side
			var sides := [2, 3] if front < 2 else [0, 1]
			var rr := Rect2(Vector2(r.position * C), Vector2(r.size * C))
			for sd in sides:
				var so: Vector2 = Vector2(dirs[sd])
				var sl := (rr.size.x if sd < 2 else rr.size.y)
				for k in 2:
					var t := sl * (0.27 + k * 0.46)
					var root := (Vector2(rr.position.x + t, rr.position.y if sd == 0 else rr.end.y) if sd < 2 \
							else Vector2(rr.position.x if sd == 2 else rr.end.x, rr.position.y + t))
					var along2 := Vector2(1, 0) if sd < 2 else Vector2(0, 1)
					var foot := root + so * 13.0
					var poly := PackedVector2Array([root - along2 * 3.5, root + along2 * 3.5, foot + along2 * 2.5, foot - along2 * 2.5])
					if relief:
						var hi := Color(height(9.0), height(9.0), height(9.0))
						var lo := Color(height(2.0), height(2.0), height(2.0))
						draw_polygon(poly, PackedColorArray([hi, hi, lo, lo]))
					else:
						draw_colored_polygon(poly, _wall_base(r.position))
						_tex_poly(poly, bi, k + sd * 2, 1.0)
		elif kind == "industry" or kind == "warehouse":
			# barrels and crates stacked in the yard round the works
			for k in range(-1, length + 1):
				for d in [1, 2]:
					for side in [front, [1, 0, 3, 2][front]]:
						var so: Vector2i = dirs[side]
						var base := Vector2i(r.position.x, r.position.y) if side == 0 else (Vector2i(r.position.x, r.end.y - 1) if side == 1 \
								else (Vector2i(r.position.x, r.position.y) if side == 2 else Vector2i(r.end.x - 1, r.position.y)))
						var c: Vector2i = base + along * k + so * d
						if not area.has_point(c) or map.get_t(c) != T.OPEN or map.is_road(c) or _h(c.x, c.y, 334) > 0.16:
							continue
						_crates(c, map.center_of(c), 1 + int(_h(c.x, c.y, 335) * 3.0))


## An awning over a shop front: faded, dirty canvas sagging between its ribs, or corrugated tin. `out`: away from the wall.
func _draw_awning(c: Vector2i, out: Vector2, metal: bool, canvas: Color) -> void:
	var r := Rect2(Vector2(c) * C, Vector2(C, C))
	if relief:  # it slopes down from the wall
		var pts := PackedVector2Array([r.position, r.position + Vector2(C, 0), r.end, r.position + Vector2(0, C)])
		var cols := PackedColorArray()
		for p in pts:
			var v := height(7.0 - (p - r.get_center()).dot(out) / C * 3.0)
			cols.append(Color(v, v, v))
		draw_polygon(pts, cols)
		return
	if metal:
		draw_set_transform(r.get_center(), out.angle() - PI * 0.5, Vector2.ONE)
		var from := Rect2(Vector2(posmod(c.x * 32 if out.x == 0.0 else c.y * 32, 224), posmod((c.x + c.y) * 32, 224)), Vector2(32, 32))
		draw_texture_rect_region(art("roof_iron"), Rect2(-8, -8, 16, 16), from, Color(0.4, 0.395, 0.38))
		draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	else:
		draw_rect(r, canvas)
		_grain(r, c.x, c.y, 1.3)
		var side := out.orthogonal().abs()
		for s in 4:  # sagging between the frame's ribs
			var p0 := r.position + side * (s * 4.0)
			draw_line(p0 + side * 0.4, p0 + side * 0.4 + out.abs() * C, canvas.lightened(0.09), 0.8)
			draw_line(p0 + side * 2.4, p0 + side * 2.4 + out.abs() * C, canvas.darkened(0.16), 1.6)
	_stain(r.position + Vector2(_h(c.x, c.y, 338), _h(c.x, c.y, 339)) * C, 8.0, Color(0.05, 0.043, 0.036, 0.6), c.x, c.y)


func _draw_washing(bi: int, pa: Vector2, pb: Vector2, horiz: bool) -> void:
	for p in [pa, pb]:
		draw_circle(p, 1.2, Color(height(12.0), height(12.0), height(12.0)) if relief else DARK_WOOD)
	draw_line(pa, pb, Color(height(9.0), height(9.0), height(9.0)) if relief else Color(0.4, 0.38, 0.33), 0.5)
	for k in 7:
		var q := pa.lerp(pb, (k + 0.6) / 7.6)
		var sz := Vector2(3.0 + _h(bi, k, 334), 2.2) if horiz else Vector2(2.2, 3.0 + _h(bi, k, 334))
		var r := Rect2(q - sz * 0.5, sz)
		if relief:
			draw_rect(r, Color(height(8.0), height(8.0), height(8.0)))
		else:
			var col := Color.from_hsv(_h(bi, k, 333), 0.14, 0.36 + _h(bi, k, 335) * 0.08)
			draw_rect(r, col)
			draw_rect(Rect2(r.get_center() - Vector2(sz.x, 0.5) * 0.5, Vector2(sz.x, 0.5)) if horiz else Rect2(r.get_center() - Vector2(0.5, sz.y) * 0.5, Vector2(0.5, sz.y)), col.lightened(0.15))


# ---------------------------------------------------------------- heavy industry and statues

## Railway sidings: rusting rails spiked to old sleepers in a bed of gravel, on whatever ground they cross.
func _draw_rails(area: Rect2i) -> void:
	for rl in map.rails:
		var start: Vector2i = rl[0]
		var n: int = rl[1]
		var y := (start.y + 0.5) * C
		for x in range(maxi(start.x, area.position.x), mini(start.x + n, area.end.x)):
			var o := Vector2(x * C, y)
			if absf(start.y - area.get_center().y) > area.size.y:
				continue
			if not relief:
				_surface("ground_gravel", Rect2(o.x, y - 8, C, 16), Color(0.85, 0.82, 0.78))
			for side in [-9.0, 9.0]:
				for k in 2:
					_sprite("pebbles%d" % ((x + k) % 4), o + Vector2(k * 8.0, side + _h(x, k, 340) * 3.0 - 1.5), _h(x, k, 341) * TAU, Vector2.ONE * 0.9, Color(0.95, 0.9, 0.84))
			for k in 3:
				var v := _h(x * 3 + k, start.y, 342)
				if v > 0.05:
					_sprite("plank%d" % (2 if v < 0.7 else 0), o + Vector2(k * 5.33 + 1.6, (v - 0.5) * 1.5), PI * 0.5 + (v - 0.5) * 0.12, Vector2(0.86, 1.15), Color(0.75, 0.72, 0.7).darkened(v * 0.2), 1.0)
			for dy in [-5.0, 5.0]:
				if relief:
					draw_rect(Rect2(o.x, y + dy - 0.8, C, 1.6), Color(height(2.6), height(2.6), height(2.6)))
				else:
					draw_rect(Rect2(o.x, y + dy - 1.2, C, 2.4), Color(0.14, 0.1, 0.075))
					draw_rect(Rect2(o.x, y + dy - 0.6, C, 1.2), Color(0.3, 0.25, 0.21).lightened(_h(x, int(dy), 343) * 0.08))


func _draw_crate_stack(c: Vector2i) -> void:
	var o := Vector2(c) * C
	var stage := map.wall_stage(c)
	for k in 3:
		if stage > 0 and _h(c.x * 3 + k, c.y, 151) < 0.3 * stage:
			continue
		var v := _h(c.x * 3 + k, c.y, 150)
		var p: Vector2 = o + [Vector2(3.8, 4.5), Vector2(11.8, 6), Vector2(6, 11.8)][k] + Vector2(v * 2.0 - 1.0, 0)
		var tint := Color.WHITE.darkened(_h(c.x * 3 + k, c.y, 152) * 0.3)
		if v < 0.35:
			_sprite("barrel%d" % (int(v * 100.0) % 4), p, v * 40.0, Vector2.ONE, tint)
		else:
			_sprite("crate%d" % (int(v * 100.0) % 4), p, (v - 0.65) * 0.8, Vector2.ONE * 0.92, tint)
	if stage > 0:
		_soot(PackedVector2Array([o, o + Vector2(C, 0), o + Vector2(C, C), o + Vector2(0, C)]), o + Vector2(8, 8), stage, c.x + c.y * 7)


## The big things: storage tanks, furnace houses, rail wagons, the great engine, machines and statues.
func _draw_prop(pr: Dictionary) -> void:
	var r: Rect2i = pr.rect
	var rr := Rect2(Vector2(r.position * C), Vector2(r.size * C))
	var m := rr.get_center()
	var sd: int = pr.seed
	var two := sd % 2
	if r.position.x % 2 == 0:
		_stain(m + rr.size * 0.3, rr.size.x * 0.5, Color(0.03, 0.027, 0.024, 0.5), r.position.x, r.position.y)
	match pr.kind:
		"tank":
			_sprite("tank%d" % two, m, (sd % 628) * 0.01, Vector2.ONE * rr.size.x / 48.0, Color.WHITE.darkened((sd % 5) * 0.05))
		"furnace":
			_sprite("furnace", m, 0.0, rr.size / Vector2(64, 48))
		"wagon":
			_sprite("wagon", m, 0.0, rr.size / Vector2(96, 32))
		"engine":
			_sprite("engine", m, 0.0, rr.size / Vector2(80, 96))
		"press", "lathe":
			if map.get_t(r.position) != T.LOW:
				return  # wrecked: only scrap is left
			if pr.kind == "press":
				_sprite("press%d" % two, m, 0.0, rr.size / Vector2(32, 32))
			else:
				_sprite("lathe", m, 0.0, rr.size / Vector2(48, 32))
		"cogwheel":
			_sprite("cogwheel%d" % two, m, 0.0, rr.size / Vector2(32, 32))
		"statue":
			_sprite("statue%d" % two, m, 0.0, rr.size / Vector2(32, 32))


## Earth thrown up along the lip of a trench.
func _draw_spoil(c: Vector2i) -> void:
	for d in [Vector2i(0, -1), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(1, 0)]:
		if map.get_t(c + d) == T.TRENCH:
			continue
		var side := Vector2(d).orthogonal()
		for k in 2:
			var v := _h(c.x * 2 + k, c.y, 170 + d.x * 3 + d.y)
			_sprite("mound%d" % (int(v * 30.0) % 3), map.center_of(c) + Vector2(d) * (10.5 + v * 2.0) + side * (k * 8.0 - 4.0), v * 20.0, Vector2.ONE * (0.6 + v * 0.35))


## A trench: a dug channel with a muddy floor and duckboards, its walls shored with planks.
func _draw_trench(c: Vector2i) -> void:
	var o := Vector2(c) * C
	var mid := o + Vector2(8, 8)
	var sides := [Vector2i(0, -1), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(1, 0)]
	var deep := 5.0
	if relief:
		draw_rect(Rect2(o, Vector2(C, C)), Color(height(-deep), height(-deep), height(-deep)))
	else:
		_surface("ground_earth", Rect2(o, Vector2(C, C)), Color(0.62, 0.58, 0.54))
		if _h(c.x, c.y, 160) < 0.4:
			_stain(mid, 11.0, Color(0.035, 0.035, 0.033, 0.7), c.x, c.y)  # standing wet
	var vertical := map.get_t(c + sides[0]) == T.TRENCH or map.get_t(c + sides[1]) == T.TRENCH
	if _h(c.x, c.y, 161) > 0.08:
		_sprite("duckboard%d" % (int(_h(c.x, c.y, 162) * 2.0) % 2), mid, (PI * 0.5 if vertical else 0.0) + (_h(c.x, c.y, 163) - 0.5) * 0.1, Vector2(0.98, 0.95), Color(0.72, 0.7, 0.67), deep)
	for d in sides:
		if map.get_t(c + d) == T.TRENCH:
			continue
		var v := _h(c.x, c.y, 164 + d.x + d.y * 3)
		_sprite("plank%d" % (int(v * 30.0) % 3), mid + Vector2(d) * 7.0, Vector2(d).angle() + PI * 0.5 + (v - 0.5) * 0.08, Vector2(0.86, 0.9), Color(0.8, 0.77, 0.74), 1.5)
