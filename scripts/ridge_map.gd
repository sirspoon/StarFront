class_name RidgeMap
extends RefCounted
## Builds the Cinder Ridge battlefield for BattleMap: rolling grassland, higher towards a long
## ridge that wanders north to south across the middle, with the Cinder Redoubt on its top. Trench
## lines follow the slopes just below the crest on both sides, tied in with bunkers and with barbed
## wire strung in front; dugouts and sandbagged posts hold the high spots nearer each edge. Everything
## is placed by the lie of the land, which is made first.

const T := BattleMap.T
const W := BattleMap.W
const H := BattleMap.H
const TRACK_CLEAR := 2.3   # cells either side of a track kept free of trenches, wire and craters

var m: BattleMap
var rng: RandomNumberGenerator
var redoubt := Rect2i()    # the two bunkers and the yard between
var lines := [{}, {}]      # the trench line on the west and the east slope: y -> x


func _init(map: BattleMap) -> void:
	m = map
	rng = map.rng


func make() -> void:
	_shape_land()
	_place_redoubt()
	_lay_tracks()
	for side in 2:
		_trace_line(side)
	_farms()
	m._crumble_walls()
	m._make_windows()
	_build_redoubt()
	for side in 2:
		_line_bunkers(side)
		_outposts(side)
	for side in 2:
		_dig_line(side)
		_string_wire(side)
	_field_walls()
	for i in 44:
		m._make_crater()
	for i in 5:
		_wreck()
	for i in 8:
		m._make_rubble_patch()
	for i in 34:
		m._make_scrub()
	for t in m.tracks:  # (scrub and the like may have strayed onto them)
		for p in t:
			_clear_track(p)
	_level_buildings()


# ---------------------------------------------------------------- the land

## Rolling ground over the whole map: broad hills and hollows, smaller folds in them, and the long
## rise in the middle. Neither side starts higher than the other.
func _shape_land() -> void:
	var broad := _noise(1.0 / 52.0)
	var folds := _noise(1.0 / 21.0)
	var wander := _noise(1.0 / 60.0)
	broad.domain_warp_enabled = true
	broad.domain_warp_amplitude = 14.0
	broad.domain_warp_frequency = 1.0 / 45.0
	m.zs.resize(W * H)
	var ends := [0.0, 0.0]
	for y in H:
		var crest := W * 0.5 + wander.get_noise_1d(y) * 13.0
		var swell := 1.0 + wander.get_noise_1d(y + 500.0) * 0.4
		for x in W:
			var d := (x - crest) / 19.0
			var mid := Vector2(x - W * 0.5, y - H * 0.5).length() / 15.0
			var z := 34.0 * swell * exp(-d * d * 0.5) + 20.0 * exp(-mid * mid * 0.5) \
					+ 27.0 * broad.get_noise_2d(x, y) + 13.0 * folds.get_noise_2d(x, y)
			m.zs[y * W + x] = z
			if x < 50:
				ends[0] += z / (50.0 * H)
			elif x >= W - 50:
				ends[1] += z / (50.0 * H)
	var low := INF
	for y in H:
		for x in W:  # take out any tilt from one side's end to the other's
			m.zs[y * W + x] -= (ends[1] - ends[0]) * (float(x) / W - 0.5) * 1.45
			low = minf(low, m.zs[y * W + x])
	m.z_top = 0.0
	for i in m.zs.size():
		m.zs[i] -= low
		m.z_top = maxf(m.z_top, m.zs[i])
	m.hilly = true


func _noise(freq: float) -> FastNoiseLite:
	var n := FastNoiseLite.new()
	n.seed = rng.randi() % 1000000
	n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	n.fractal_type = FastNoiseLite.FRACTAL_NONE
	n.frequency = freq
	return n


func _z(x: int, y: int) -> float:
	return m.zs[clampi(y, 0, H - 1) * W + clampi(x, 0, W - 1)]


## Buildings stand on ground dug level for them, running back into the slope around.
func _level_buildings() -> void:
	for b in m.buildings:
		var mean := 0.0
		for x in range(b.position.x, b.end.x):
			for y in range(b.position.y, b.end.y):
				mean += _z(x, y) / b.get_area()
		for x in range(maxi(0, b.position.x - 3), mini(W, b.end.x + 3)):
			for y in range(maxi(0, b.position.y - 3), mini(H, b.end.y + 3)):
				var out := maxi(maxi(b.position.x - x, x - b.end.x + 1), maxi(b.position.y - y, y - b.end.y + 1))
				m.zs[y * W + x] = lerpf(mean, m.zs[y * W + x], clampf(out / 4.0, 0.0, 1.0))


# ---------------------------------------------------------------- the redoubt

## On the highest ground near the middle.
func _place_redoubt() -> void:
	var best := Vector2i(W / 2, H / 2)
	for x in range(W / 2 - 7, W / 2 + 8):
		for y in range(H / 2 - 9, H / 2 + 10):
			if _z(x, y) > _z(best.x, best.y):
				best = Vector2i(x, y)
	redoubt = Rect2i(best - Vector2i(7, 4), Vector2i(15, 8))
	m.objective_rect = Rect2(Vector2(redoubt.grow(3).position) * BattleMap.CELL, Vector2(redoubt.grow(3).size) * BattleMap.CELL)
	m.plaza = Rect2i(redoubt.position, Vector2i.ZERO)  # (no paving here)


## Two long bunkers back to back, slits to the west and the east, a yard between them open at both ends,
## and a trench round it all.
func _build_redoubt() -> void:
	m._build_bunker(Rect2i(redoubt.position, Vector2i(5, 8)), 2, false)
	m._build_bunker(Rect2i(redoubt.position + Vector2i(10, 0), Vector2i(5, 8)), 0, false)
	for y in [redoubt.position.y - 1, redoubt.end.y]:  # sandbags half closing the yard's ends
		m._set_low(Vector2i(redoubt.position.x + 5, y), BattleMap.LowKind.SANDBAGS)
		m._set_low(Vector2i(redoubt.position.x + 9, y), BattleMap.LowKind.SANDBAGS)
	m._set_low(redoubt.position + Vector2i(7, 1), BattleMap.LowKind.CRATES)
	m._set_low(redoubt.position + Vector2i(7, 6), BattleMap.LowKind.CRATES)
	var ring := redoubt.grow(3)
	var mid := ring.get_center()
	for c in m._ring(ring):
		if absi(c.x - mid.x) > 2:
			m._dig_cell(c)
	for a in [-0.75, 0.75, PI - 0.75, PI + 0.75]:  # sandbagged posts at its corners
		for attempt in 6:
			var o := Vector2(mid) + Vector2(cos(a) * 16.0, sin(a) * 15.0) + Vector2(rng.randf_range(-2, 2), rng.randf_range(-2, 2))
			if m._fighting_position(o, a, "arc"):
				break


# ---------------------------------------------------------------- tracks

## Two cart tracks winding from edge to edge over the lowest places in the ridge, and one from each
## edge up to the redoubt: the ways through the wire and trenches, for vehicles above all.
func _lay_tracks() -> void:
	for y0 in [int(H * 0.2), int(H * 0.8)]:
		var over := Vector2(W * 0.5, y0)
		var low := INF
		for y in range(y0 - 7, y0 + 8):  # the saddle
			var top := 0.0
			for x in range(W / 2 - 14, W / 2 + 15):
				top = maxf(top, _z(x, y))
			if top < low:
				low = top
				over.y = y
		_track([Vector2(-1, y0 + rng.randf_range(-6, 6)), Vector2(38, y0 + rng.randf_range(-7, 7)), over,
				Vector2(W - 38, y0 + rng.randf_range(-7, 7)), Vector2(W + 1, y0 + rng.randf_range(-6, 6))])
	var c := Vector2(redoubt.get_center())
	for side in [-1.0, 1.0]:
		_track([Vector2(c.x + side * 15.0, c.y), Vector2(c.x + side * 34.0, c.y + rng.randf_range(-6, 6)),
				Vector2(c.x + side * 56.0, H * 0.5 + rng.randf_range(-7, 7)), Vector2(W * 0.5 + side * (W * 0.5 + 1), H * 0.5 + rng.randf_range(-7, 7))])


## A smooth track through these points, remembered as points a third of a cell apart.
func _track(pts: Array) -> void:
	var curve := Curve2D.new()
	for i in pts.size():
		var slope: Vector2 = (pts[mini(i + 1, pts.size() - 1)] - pts[maxi(i - 1, 0)]) * 0.2
		curve.add_point(pts[i], -slope, slope)
	curve.bake_interval = 0.34
	var out := curve.get_baked_points()
	m.tracks.append(out)
	for p in out:
		var r := ceili(TRACK_CLEAR)
		for dx in range(-r, r + 1):
			for dy in range(-r, r + 1):
				var c := Vector2i(p.floor()) + Vector2i(dx, dy)
				if m.in_bounds(c) and (Vector2(c) + Vector2(0.5, 0.5)).distance_to(p) <= TRACK_CLEAR:
					m.track_mask[c.y * W + c.x] = 1


func _clear_track(p: Vector2) -> void:
	for dx in range(-1, 2):
		for dy in range(-1, 2):
			var c := Vector2i(p.floor()) + Vector2i(dx, dy)
			var t := m.get_t(c)
			if m.in_bounds(c) and (t == T.BUSH or t == T.RUBBLE or t == T.HEDGE):
				m.set_t(c, T.OPEN)


# ---------------------------------------------------------------- the trench lines

## Where a side's trench line runs: down the slope from the crest far enough that men in it see
## the ground below them, following the shape of the hill.
func _trace_line(side: int) -> void:
	var out := -1 if side == 0 else 1
	var raw: Array = []
	for y in H:
		var crest := W / 2
		for x in range(W / 2 - 13, W / 2 + 14):
			if _z(x, y) > _z(crest, y):
				crest = x
		var x := crest + out * 7
		while absi(x - crest) < 22 and _z(x, y) > _z(crest, y) - 9.0:
			x += out
		if absi(y - redoubt.get_center().y) < 15:  # well clear of the redoubt
			var edge := redoubt.position.x - 12 if side == 0 else redoubt.end.x + 11
			x = mini(x, edge) if side == 0 else maxi(x, edge)
		raw.append(float(clampi(x, 46, W / 2 - 6) if side == 0 else clampi(x, W / 2 + 6, W - 47)))
	var from: int = redoubt.get_center().y
	for y in range(from + 1, H):  # no sharp swings: it zig-zags enough as it is
		raw[y] = clampf(raw[y], raw[y - 1] - 0.45, raw[y - 1] + 0.45)
	for y in range(from - 1, -1, -1):
		raw[y] = clampf(raw[y], raw[y + 1] - 0.45, raw[y + 1] + 0.45)
	for y in H:
		var sum := 0.0
		var n := 0
		for k in range(maxi(0, y - 5), mini(H, y + 6)):
			sum += raw[k]
			n += 1
		lines[side][y] = roundi(sum / n)


## Bunkers built into the line, slits looking down the slope.
func _line_bunkers(side: int) -> void:
	var skip := rng.randi() % 4
	var ys := [9, 34, 66, 90]
	for i in 4:
		if i == skip:
			continue
		for attempt in 12:
			var y: int = ys[i] + rng.randi_range(-6, 6)
			var x: int = lines[side][clampi(y, 0, H - 1)]
			var r := Rect2i(x if side == 0 else x - 3, y - 2, 4, 5)
			if _bunker_in(r, 2 if side == 0 else 0):
				break


## A bunker at r if there's room, with a trench round its back and sides to join it to the line.
func _bunker_in(r: Rect2i, facing: int) -> bool:
	if r.position.y < 2 or r.end.y > H - 2 or m._overlaps(r.grow(2)):
		return false
	for x in range(r.position.x - 1, r.end.x + 1):
		for y in range(r.position.y - 1, r.end.y + 1):
			var t := m.get_t(Vector2i(x, y))
			if m.is_track(Vector2i(x, y)) or not (t == T.OPEN or t == T.RUBBLE or t == T.BUSH):
				return false
	m._build_bunker(r, facing)
	var front_x := r.position.x - 1 if facing == 2 else r.end.x
	for c in m._ring(r.grow(1)):
		if c.x != front_x:
			m._dig_cell(c)
	return true


## The fire trench, in short straight lengths with a jog between them, and the trenches running back
## from it over the crest.
func _dig_line(side: int) -> void:
	var out := -1 if side == 0 else 1
	var pts: Array = []
	var y := 2
	var jog := 1
	while y < H - 2:
		pts.append(Vector2i(lines[side][y] + jog, y))
		pts.append(Vector2i(lines[side][mini(y + 3, H - 3)] + jog, mini(y + 3, H - 3)))
		y += rng.randi_range(5, 7)
		jog = -1 if jog > 0 else 1
	var gap := rng.randi_range(5, 8)
	for k in range(pts.size() - 1):
		gap -= 1
		if gap <= 0 and k % 2 == 1:
			gap = rng.randi_range(7, 11)  # a way across, for men and wire parties
			continue
		m._dig(pts[k], pts[k + 1], false)
	# back to the redoubt
	var ring := redoubt.grow(3)
	for yy in [ring.position.y + 2, ring.end.y - 3]:
		var from := Vector2i(lines[side][yy], yy)
		var to := Vector2i(ring.position.x if side == 0 else ring.end.x - 1, yy)
		_winding(from, to)
	# and over the crest, for men coming up to the line
	for yy in [rng.randi_range(10, 24), rng.randi_range(76, 90)]:
		var from := Vector2i(lines[side][yy], yy)
		_winding(from, from + Vector2i(-out * rng.randi_range(8, 12), rng.randi_range(-3, 3)))


func _winding(a: Vector2i, b: Vector2i) -> void:
	var at := a
	var n := maxi(1, absi(b.x - a.x) / 4)
	for k in range(1, n + 1):
		var to := Vector2i(roundi(lerpf(a.x, b.x, float(k) / n)), roundi(lerpf(a.y, b.y, float(k) / n)) + (0 if k == n else (1 if k % 2 == 0 else -1)))
		m._dig(at, to, false)
		at = to


## Two strands of wire a stone's throw down the slope from the line, with gaps to get through.
func _string_wire(side: int) -> void:
	var out := -1 if side == 0 else 1
	var gap := rng.randi_range(9, 15)
	for strand in [0, 1]:
		var last := -1
		var g := gap
		for y in range(1, H - 1):
			g -= 1
			var x: int = lines[side][y] + out * (5 + strand * 3)
			if g <= 0:
				if g <= -3:
					g = 12 + int(m._h(y / 10, side) * 8.0)
				last = -1
				continue
			_wire(Vector2i(x, y))
			last = x


func _wire(c: Vector2i) -> void:
	if m.in_bounds(c) and m.get_t(c) == T.OPEN and not m.is_track(c):
		m.set_t(c, T.WIRE)


# ---------------------------------------------------------------- the rest of the field

## Each side's own ground: its two best hilltops held, one by a bunker, one by a dug-in post, both
## looking towards the ridge.
func _outposts(side: int) -> void:
	var tops: Array = []
	var x0 := 24 if side == 0 else W - 46
	for x in range(x0, x0 + 22):
		for y in range(7, H - 7):
			tops.append([_z(x, y), Vector2i(x, y)])
	tops.sort_custom(func(a, b): return a[0] > b[0])
	var held: Array = []
	for t in tops:
		var c: Vector2i = t[1]
		if held.any(func(o): return o.distance_squared_to(c) < 26 * 26):
			continue
		var done := false
		if held.size() == 0:
			done = _bunker_in(Rect2i(c - Vector2i(2, 2), Vector2i(4, 5)), 0 if side == 0 else 2)
			if done:  # wings of trench either side of it
				var fx := c.x + (1 if side == 0 else -2)
				m._dig(Vector2i(fx, c.y - 3), Vector2i(fx - 1, c.y - 9), false)
				m._dig(Vector2i(fx, c.y + 3), Vector2i(fx - 1, c.y + 9), false)
		else:
			done = not m.is_track(c) and m._fighting_position(Vector2(c), 0.0 if side == 0 else PI, "ring" if rng.randf() < 0.5 else "arc")
		if done:
			held.append(c)
			if held.size() >= 3:
				return


## A ruined farmhouse or two on each side.
func _farms() -> void:
	for side in 2:
		for k in 2:
			for attempt in 20:
				var size := Vector2i(rng.randi_range(8, 11), rng.randi_range(6, 8))
				var at := Vector2i(rng.randi_range(18, 40), rng.randi_range(4, H / 2 - 10) + k * H / 2)
				if side == 1:
					at.x = W - at.x - size.x
				var r := Rect2i(at, size)
				if m._overlaps(r.grow(4)) or _tracked(r.grow(1)):
					continue
				m._make_ruin(r, "home")
				break


func _tracked(r: Rect2i) -> bool:
	for x in range(r.position.x, r.end.x):
		for y in range(r.position.y, r.end.y):
			if m.is_track(Vector2i(x, y)):
				return true
	return false


## Old field boundaries: broken dry-stone walls and hedges, wandering across the slopes.
func _field_walls() -> void:
	for i in 16:
		var p := Vector2(rng.randf_range(18, 50), rng.randf_range(4, H - 4))
		if i % 2 == 1:
			p.x = W - p.x
		var a := rng.randf() * TAU
		var stone := rng.randf() < 0.65
		for k in rng.randi_range(9, 20):
			var c := Vector2i(p)
			a += rng.randf_range(-0.12, 0.12)
			p += Vector2.from_angle(a)
			if c.x < 17 or c.x > W - 18 or m.get_t(c) != T.OPEN or m.is_track(c) or not m.in_bounds(c) or rng.randf() < 0.2 or _by_sandbags(c):
				continue
			if stone:
				m._set_low(c, BattleMap.LowKind.STONE)
			else:
				m.set_t(c, T.HEDGE)


func _by_sandbags(c: Vector2i) -> bool:
	for dx in range(-3, 4):
		for dy in range(-3, 4):
			var n := c + Vector2i(dx, dy)
			if m.get_t(n) == T.LOW and m.low_kind[n.y * W + n.x] == BattleMap.LowKind.SANDBAGS:
				return true
	return false


## Was any of r trench on this map (as it was before the wreck was put there)?
func _trenched(r: Rect2i, was: PackedByteArray) -> bool:
	for x in range(r.position.x, r.end.x):
		for y in range(r.position.y, r.end.y):
			if m.in_bounds(Vector2i(x, y)) and was[y * W + x] == T.TRENCH:
				return true
	return false


## A burnt-out vehicle, clear of the tracks and trenches.
func _wreck() -> void:
	for attempt in 10:
		var before := m.wrecks.size()
		var kept := m.grid.duplicate()
		m._make_wreck()
		if m.wrecks.size() == before:
			continue
		if not _tracked((m.wrecks[-1][0] as Rect2i).grow(1)) and not _trenched(m.wrecks[-1][0], kept) and not redoubt.grow(5).intersects(m.wrecks[-1][0]):
			return
		m.grid = kept
		var gone: Array = m.wrecks.pop_back()
		var was: Vector2 = m.scorches.pop_back()[0]
		if not m.fire_points.is_empty() and m.fire_points[-1].distance_to(was) < 20.0 and gone != null:
			m.fire_points.pop_back()
