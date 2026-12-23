class_name CoverView
extends Node2D
## The Cover view: colours the ground by what it gives a soldier, so it's clear at a glance
## which walls still stand and where men can take cover. Shown with the Cover button (C), and
## by itself while a move order is being dragged out. Redrawn only when the view moves or the
## map changes.
##   green  - low cover (sandbags, barricades, low walls): good cover, men fire over it
##   blue   - windows: cover, and men can shoot through
##   white  - standing walls and wrecks: block sight and shots, no way through
##   yellow - rubble and craters: some cover
##   olive  - bushes (hide a still man) and hedges (block sight)
##   red    - barbed wire: no cover, very slow to cross
##   orange - molten ground: burns men until it cools
## On hilly maps the height of the ground lies faintly under all that: blue in the lowest hollows, through
## green and yellow, to red on the tops, with a contour line every 2 metres.
## Collapsed walls are left uncoloured: they're gone.
## Neighbouring squares of one kind are joined into a single shape, with a line only round its
## outside. It's all drawn as rectangles rather than outlines, because those batch.

const C := BattleMap.CELL

enum Kind { NONE, LOW, WINDOW, SOLID, TRENCH, ROUGH, BUSH, HEDGE, HOT }

## Each kind's fill colour, edge colour and edge width (0 = no edge).
const LOOK := {
	Kind.LOW: [Color(0.3, 1.0, 0.35, 0.38), Color(0.4, 1.0, 0.45, 0.85), 1.2],
	Kind.WINDOW: [Color(0.35, 0.7, 1.0, 0.45), Color(0.5, 0.8, 1.0, 0.9), 1.2],
	Kind.SOLID: [Color(0.95, 0.95, 1.0, 0.22), Color(1, 1, 1, 0.75), 1.0],
	Kind.TRENCH: [Color(0.75, 0.45, 0.2, 0.4), Color(), 0.0],
	Kind.ROUGH: [Color(1.0, 0.85, 0.3, 0.2), Color(), 0.0],
	Kind.BUSH: [Color(0.6, 0.75, 0.3, 0.35), Color(), 0.0],
	Kind.HEDGE: [Color(0.45, 0.6, 0.25, 0.5), Color(0.6, 0.75, 0.35, 0.9), 1.0],
	Kind.HOT: [Color(1.0, 0.45, 0.1, 0.4), Color(), 0.0],
}

var main: Node
var map: BattleMap
var window := Rect2i()
var showing := false
var px := 1.0   # the size of a screen pixel in map units: edges are never thinner than this


func setup(m: Node) -> void:
	main = m
	map = m.map
	z_index = 9
	map.cells_changed.connect(func(_c): queue_redraw())
	map.cells_changed_heat.connect(queue_redraw)
	visible = false
	if map.hilly and DisplayServer.get_name() != "headless":
		var mat := ShaderMaterial.new()
		mat.shader = preload("res://scripts/height_view.gdshader")
		mat.set_shader_parameter("land", ImageTexture.create_from_image(MapView.land_image(map)))
		mat.set_shader_parameter("land_texel", Vector2.ONE / Vector2(BattleMap.W, BattleMap.H))
		mat.set_shader_parameter("land_top", map.z_top)
		mat.set_shader_parameter("line_every", BattleMap.UNITS_PER_M * 2.0)
		var heights := ColorRect.new()
		heights.size = map.world_size()
		heights.material = mat
		heights.show_behind_parent = true
		heights.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(heights)


func wanted() -> bool:
	return main.cover_mode or main.t_mode in ["line", "line_face", "held"] or main.right_held


func _process(_dt: float) -> void:
	var want: bool = wanted() and main.started
	if want != showing:
		showing = want
		visible = want
		queue_redraw()
	if not showing:
		return
	var cam: Camera2D = main.camera
	var half := get_viewport_rect().size * 0.5 / cam.zoom
	var w := Rect2i(map.cell_of(cam.position - half) - Vector2i(2, 2), Vector2i((half * 2.0) / C) + Vector2i(5, 5))
	var p := 1.02 / get_screen_transform().get_scale().x
	if w != window or not is_equal_approx(p, px):
		window = w
		px = p
		queue_redraw()


func _draw() -> void:
	if not showing:
		return
	var area := window.intersection(Rect2i(0, 0, BattleMap.W, BattleMap.H))
	if not area.has_area():
		return
	# The kinds of the squares in view, with a ring of one square round them, so that every square
	# in view has neighbours to compare with. Molten ground is kept apart: it lies under the rest.
	var stride := area.size.x + 2
	var kinds := PackedByteArray()
	kinds.resize(stride * (area.size.y + 2))
	var hot := kinds.duplicate()
	var any_hot := false
	for y in area.size.y + 2:
		for x in stride:
			var c := area.position + Vector2i(x - 1, y - 1)
			if c.x < 0 or c.y < 0 or c.x >= BattleMap.W or c.y >= BattleMap.H:
				continue
			var t := map.get_t(c)
			kinds[y * stride + x] = _kind_of(t)
			if map.is_hot(c) and map.walkable(c):
				hot[y * stride + x] = Kind.HOT
				any_hot = true
			if t == BattleMap.T.WIRE:
				_draw_wire(Vector2(c) * C)
	if any_hot:
		_draw_fills(hot, stride, area)
	_draw_fills(kinds, stride, area)
	_draw_edges(kinds, stride, area)


func _kind_of(t: int) -> int:
	match t:
		BattleMap.T.LOW:
			return Kind.LOW
		BattleMap.T.WINDOW:
			return Kind.WINDOW
		BattleMap.T.WALL, BattleMap.T.WRECK:
			return Kind.SOLID
		BattleMap.T.TRENCH:
			return Kind.TRENCH
		BattleMap.T.RUBBLE, BattleMap.T.CRATER:
			return Kind.ROUGH
		BattleMap.T.BUSH:
			return Kind.BUSH
		BattleMap.T.HEDGE:
			return Kind.HEDGE
	return Kind.NONE


func _draw_wire(p: Vector2) -> void:
	var col := Color(1.0, 0.3, 0.25, 0.9)
	draw_line(p + Vector2(3, 3), p + Vector2(C - 3, C - 3), col, 1.4)
	draw_line(p + Vector2(3, C - 3), p + Vector2(C - 3, 3), col, 1.4)


## Colours the squares, one rectangle for each run of the same kind along a row.
func _draw_fills(kinds: PackedByteArray, stride: int, area: Rect2i) -> void:
	for y in area.size.y:
		var row := (y + 1) * stride + 1
		var x := 0
		while x < area.size.x:
			var k := kinds[row + x]
			var from := x
			while x < area.size.x and kinds[row + x] == k:
				x += 1
			if k != Kind.NONE:
				var p := Vector2(area.position + Vector2i(from, y)) * C
				draw_rect(Rect2(p, Vector2((x - from) * C, C)), LOOK[k][0])


## Draws the line round each joined shape, just inside its outer edge. The strips never overlap,
## so the see-through colour stays even at the corners.
func _draw_edges(kinds: PackedByteArray, stride: int, area: Rect2i) -> void:
	for y in area.size.y:
		for x in area.size.x:
			var i := (y + 1) * stride + x + 1
			var k := kinds[i]
			if k == Kind.NONE or LOOK[k][2] == 0.0:
				continue
			var col: Color = LOOK[k][1]
			var w := maxf(LOOK[k][2], px)
			var p := Vector2(area.position + Vector2i(x, y)) * C
			var up := kinds[i - stride] != k
			var down := kinds[i + stride] != k
			var left := kinds[i - 1] != k
			var right := kinds[i + 1] != k
			if up:
				draw_rect(Rect2(p, Vector2(C, w)), col)
			if down:
				draw_rect(Rect2(p + Vector2(0, C - w), Vector2(C, w)), col)
			var top := w if up else 0.0
			var tall := C - top - (w if down else 0.0)
			if left:
				draw_rect(Rect2(p + Vector2(0, top), Vector2(w, tall)), col)
			if right:
				draw_rect(Rect2(p + Vector2(C - w, top), Vector2(w, tall)), col)
			# Where the shape turns inwards, the lines of the squares either side stop at this
			# square's corner: fill the corner in.
			var dot := Vector2(w, w)
			if not up and not left and kinds[i - stride - 1] != k:
				draw_rect(Rect2(p, dot), col)
			if not up and not right and kinds[i - stride + 1] != k:
				draw_rect(Rect2(p + Vector2(C - w, 0), dot), col)
			if not down and not left and kinds[i + stride - 1] != k:
				draw_rect(Rect2(p + Vector2(0, C - w), dot), col)
			if not down and not right and kinds[i + stride + 1] != k:
				draw_rect(Rect2(p + Vector2(C - w, C - w), dot), col)
