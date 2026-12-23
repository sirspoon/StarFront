class_name HeightPainter
extends MapPainter
## Paints one tile as a height map (black = low, white = high; see MapPainter.height) for the shadows
## and the lighting. It goes through the same things as MapPainter in the same order: whatever is
## laid down as a sprite or a slab is laid down here as its height, in the same place.


func _init() -> void:
	relief = true


func _hc(z: float) -> Color:
	var v := height(z)
	return Color(v, v, v)


## A thing from the scenery sheet: its height picture, however it's tinted.
func _sprite(what: String, at: Vector2, turn := 0.0, grow := Vector2.ONE, tint := Color.WHITE, sink := 0.0) -> void:
	var k := height(-sink) / GROUND  # (near enough: heights can only be scaled when drawn)
	lay(self, what, at, turn, grow, Color(k, k, k, tint.a), "scenery_h")


func _slab(r: Rect2, _col: Color, z: float, _a: int, _b: int, _grain := 1.0) -> void:
	draw_rect(r.grow(-0.35), _hc(z))


func _low_wall(c: Vector2i) -> void:
	var g := _low_wall_shape(c)
	var o := Vector2(c) * C
	if g.open_below:
		_face(PackedVector2Array([Vector2(o.x, o.y + C - LOW_H), Vector2(o.x + C, o.y + C - LOW_H), Vector2(o.x + C, o.y + C), Vector2(o.x, o.y + C)]), 2, 5.5)
	_poly(g.top, _hc(5.5))


## A front face: from z at its top (the first n points) down to the ground.
func _face(pts: PackedVector2Array, n: int, z: float) -> void:
	var cols := PackedColorArray()
	for i in pts.size():
		cols.append(_hc(z) if i < n else _hc(0.0))
	if not Geometry2D.triangulate_polygon(pts).is_empty():
		draw_polygon(pts, cols)


func _draw_wall(c: Vector2i) -> void:
	var g := _wall_geom(c)
	var z := WALL_Z if map.wall_stage(c) < 2 else WALL_Z * 0.65
	if not g.face.is_empty():
		_face(g.face, g.chain.size(), z)
	_poly(g.poly, _hc(z))


func _draw_window(c: Vector2i) -> void:
	draw_rect(_window_gap(c), _hc(4.0))
