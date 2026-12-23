class_name Insignias
extends Node2D
## Zoomed out, each unit's men or vehicles give way to one insignia that stays the same size on
## screen: a plate for the Legion, a chapel window for the Sworn, with a mark for the kind of unit
## (GameData.MARKS). The rim says whose it is: white yours, green selected, red the enemy.
## Small dots show where the men are. Everything comes from one sheet (tools/sprites/insignia.py),
## so all the insignias together cost a single draw call however many units there are.

const SHEET := preload("res://sprites/insignia.png")
const CELL := 128.0
const COLS := 6
## The sheet's cells, in order (NAMES in tools/sprites/insignia.py).
const CELLS := ["legion_edge", "legion_rim", "legion_field", "sworn_edge", "sworn_rim", "sworn_field",
		"line", "assault", "stubber", "heavy", "lance", "mortar",
		"flame", "bastion", "tank", "carrier", "buggy", "dot",
		"block", "giant"]

const ZOOM_IN := 0.76    # closer than this: the men themselves
const ZOOM_OUT := 0.70   # further than this: insignias (between the two, whichever was showing)
const FADE := 0.2        # seconds to change over
const SIZE := 42.0       # on screen
const VEHICLE_SIZE := 50.0
const GIANT_SIZE := 64.0
const APART := 1.04      # how close two insignias may come, as a share of their size
const LAYOUT_EVERY := 0.1

const OWN := Color(0.97, 0.96, 0.92)
const SELECTED := Color(0.35, 1.0, 0.4)
const ENEMY := Color(1.0, 0.24, 0.17)
const DARK := Color(0.03, 0.03, 0.03)
const MARK := Color(0.98, 0.94, 0.82)
const HEALTH := Color(0.95, 0.78, 0.36)
const PINNED := Color(1.0, 0.8, 0.2)
const BROKEN := Color(1.0, 1.0, 1.0)

var main: Node
var on := true
var shown := false      # insignias are standing in for the units
var fade := 0.0         # 0: the men, 1: the insignias
var _marks := {}        # squad -> its mark
var _at := {}           # squad -> where its insignia is drawn (only units with one showing)
var _goal := {}         # squad -> where it's heading (clear of its neighbours)
var _layout_t := 0.0
var _layout_zoom := 0.0


func setup(m: Node) -> void:
	main = m
	on = Settings.on("insignias", true)
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var mat := CanvasItemMaterial.new()
	mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED  # as clear in the dark as in the light
	material = mat


func _process(dt: float) -> void:
	if not on or not main.started:
		return
	dt /= maxf(Engine.time_scale, 0.01)
	var z: float = main.camera.zoom.x
	if z < ZOOM_OUT:
		shown = true
	elif z > ZOOM_IN:
		shown = false
	var was := fade
	fade = move_toward(fade, 1.0 if shown else 0.0, dt / FADE)
	if fade == 0.0 and was == 0.0:
		return
	for s in main.soldiers:  # the dead and the wrecks stay as they are
		s.modulate.a = 1.0 - fade if s.is_alive() and not s.is_giant else 1.0  # (a giant is plain to see from any height)
	if fade == 0.0:
		_at.clear()
		_goal.clear()
	else:
		_layout_t -= dt
		if _layout_t <= 0.0 or not is_equal_approx(z, _layout_zoom):
			_layout_t = LAYOUT_EVERY
			_layout_zoom = z
			_layout(z)
		var k := 1.0 - exp(-10.0 * dt)
		for sq in _at:
			_at[sq] = _at[sq].lerp(_goal[sq], k)
	queue_redraw()


## The men of a squad the player can see.
func _men(sq: Squad) -> Array:
	return sq.members.filter(func(m): return m.is_alive() and m.visible)


func _size(sq: Squad) -> float:
	if sq.members[0].is_giant:
		return GIANT_SIZE
	return VEHICLE_SIZE if sq.members[0].is_vehicle else SIZE


## Where each insignia goes: over the middle of its unit, nudged off any it would cover.
func _layout(z: float) -> void:
	var units: Array = []
	var pos := PackedVector2Array()
	for sq in main.squads:
		var men := _men(sq)
		if men.is_empty():
			_at.erase(sq)
			_goal.erase(sq)
			continue
		var c := Vector2.ZERO
		for m in men:
			c += m.position
		units.append(sq)
		pos.append(c / men.size())
	var home := pos.duplicate()
	for step in 8:
		for i in units.size():
			for j in range(i + 1, units.size()):
				var gap: float = (_size(units[i]) + _size(units[j])) * 0.5 * APART / z
				var d := pos[j] - pos[i]
				if absf(d.x) >= gap or absf(d.y) >= gap:
					continue
				var l := d.length()
				if l >= gap:
					continue
				var push := (d / l if l > 0.5 else Vector2.DOWN) * (gap - l) * 0.5
				pos[i] -= push
				pos[j] += push
	for i in units.size():
		var sq: Squad = units[i]
		_goal[sq] = home[i] + (pos[i] - home[i]).limit_length(SIZE * 1.5 / z)
		if not _at.has(sq) or _at[sq].distance_to(_goal[sq]) > 200.0:
			_at[sq] = _goal[sq]


## The mark most of the squad carries.
func _mark(sq: Squad) -> String:
	if not _marks.has(sq):
		var n := {}
		var best := "line"
		for m in sq.members:
			var k: String = GameData.MARKS.get(m.vkind if m.is_vehicle else m.kind, "")
			if k != "":
				n[k] = n.get(k, 0) + 1
				if n[k] > n.get(best, 0):
					best = k
		_marks[sq] = best
	return _marks[sq]


## How much of the unit is left, 0..1.
func _strength(sq: Squad) -> float:
	if sq.members[0].is_vehicle:
		return sq.avg_morale()  # (for vehicles: their hulls)
	return float(sq.present().size()) / maxi(sq.start_size, 1)


func _stamp(cell: String, c: Vector2, size: Vector2, col: Color) -> void:
	var i := CELLS.find(cell)
	draw_texture_rect_region(SHEET, Rect2(c - size * 0.5, size),
			Rect2(i % COLS * CELL, i / COLS * CELL, CELL, CELL).grow(-0.5), col)


## A plain bar, cut from the middle of the sheet's solid cell.
func _bar(r: Rect2, col: Color) -> void:
	var i := CELLS.find("block")
	draw_texture_rect_region(SHEET, r, Rect2(i % COLS * CELL + 48, i / COLS * CELL + 48, 32, 32), col)


func _draw() -> void:
	if fade <= 0.0:
		return
	var px: float = 1.0 / main.camera.zoom.x  # one point on screen
	# the men first, so no insignia is ever behind another unit's dots
	for sq in _at:
		if not sq.members[0].is_vehicle:
			var col := _rim(sq)
			for m in _men(sq):
				_stamp("dot", m.position, Vector2.ONE * 8.0 * px, Color(DARK, 0.7 * fade))
				_stamp("dot", m.position, Vector2.ONE * 5.4 * px, Color(col, 0.9 * fade))
	# lower on the screen in front, the selected units in front of everything
	var order: Array = _at.keys()
	order.sort_custom(func(a, b): return _at[a].y < _at[b].y if a.selected == b.selected else b.selected)
	for sq in order:
		_draw_one(sq, _at[sq], _size(sq) * px, px)


func _rim(sq: Squad) -> Color:
	if sq.team != main.player_team:
		return ENEMY
	return SELECTED if sq.selected else OWN


func _draw_one(sq: Squad, c: Vector2, s: float, px: float) -> void:
	var side := "sworn_" if sq.faction == "sworn" else "legion_"
	var full := Vector2(s, s)
	var field: Color = Color(GameData.FACTIONS[sq.faction].coat).darkened(0.35)
	_stamp(side + "edge", c, full, Color(DARK, 0.85 * fade))
	_stamp(side + "rim", c, full, Color(_rim(sq), fade))
	_stamp(side + "field", c, full, Color(field, fade))
	# (the arch narrows towards the top: a smaller mark, set lower)
	var arched := sq.faction == "sworn"
	_stamp(_mark(sq), c + Vector2(0, s * 0.05 if arched else 0.0), full * (0.8 if arched else 1.0), Color(MARK, fade))
	if sq.team == main.player_team or main.spectate or main.autotest:
		# how much of it is left (the enemy's losses are for you to guess)
		var w := s * 0.74
		var h := 4.0 * px
		var at := c + Vector2(-w * 0.5, s * 0.5 + 1.0 * px)
		_bar(Rect2(at, Vector2(w, h)).grow(px), Color(DARK, 0.85 * fade))
		_bar(Rect2(at, Vector2(w * clampf(_strength(sq), 0.0, 1.0), h)), Color(HEALTH, fade))
		var v = sq.vehicle()
		if v != null and not v.passengers.is_empty():
			_badge(c + Vector2(-s, -s) * 0.4, "line", px)  # troops aboard
	var how := sq.status()
	if how == "Pinned" or how == "Shaken" or how == "Routing":
		var b := c + Vector2(s, -s) * 0.4
		_stamp("dot", b, Vector2.ONE * 15.0 * px, Color(DARK, fade))
		_stamp("dot", b, Vector2.ONE * 11.0 * px, Color(BROKEN if how == "Routing" else PINNED, fade))


func _badge(c: Vector2, cell: String, px: float) -> void:
	_stamp("dot", c, Vector2.ONE * 19.0 * px, Color(DARK, fade))
	_stamp(cell, c, Vector2.ONE * 21.0 * px, Color(MARK, fade))


## One unit's insignia drawn on a panel (the summary after the battle).
func draw_mark(on_to: Control, sq: Squad, c: Vector2, s: float, alpha: float) -> void:
	var side := "sworn_" if sq.faction == "sworn" else "legion_"
	var put := func(cell: String, at: Vector2, size: float, col: Color) -> void:
		var i := CELLS.find(cell)
		on_to.draw_texture_rect_region(SHEET, Rect2(at - Vector2.ONE * size * 0.5, Vector2.ONE * size),
				Rect2(i % COLS * CELL, i / COLS * CELL, CELL, CELL).grow(-0.5), Color(col, alpha))
	put.call(side + "edge", c, s, DARK)
	put.call(side + "rim", c, s, OWN if sq.team == main.player_team else ENEMY)
	put.call(side + "field", c, s, Color(GameData.FACTIONS[sq.faction].coat).darkened(0.35))
	var arched := sq.faction == "sworn"
	put.call(_mark(sq), c + Vector2(0, s * 0.05 if arched else 0.0), s * (0.8 if arched else 1.0), MARK)


## The unit whose insignia is under a map point (the man nearest it), or null.
func unit_at(p: Vector2, team: int) -> Soldier:
	if not shown:
		return null
	var best: Squad = null
	var bd := INF
	for sq in _at:
		var d: float = _at[sq].distance_to(p)
		if sq.team == team and d < bd and d < _size(sq) * 0.55 / main.camera.zoom.x:
			bd = d
			best = sq
	if best == null:
		return null
	var men := _men(best)
	men.sort_custom(func(a, b): return a.position.distance_squared_to(p) < b.position.distance_squared_to(p))
	return men[0] if not men.is_empty() else null


## Where a squad's order markings start: its insignia when that's showing, else the middle of its men.
func place(sq: Squad) -> Vector2:
	return _at[sq] if shown and _at.has(sq) else sq.center()


## Is a squad's insignia inside a box being dragged out?
func in_box(sq: Squad, box: Rect2) -> bool:
	return shown and _at.has(sq) and box.has_point(_at[sq])
