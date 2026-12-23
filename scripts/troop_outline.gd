class_name TroopOutline
extends Node2D
## The outline round a soldier's or vehicle's picture (the "Troop outlines" option, O in battle):
## white for the player's own, green when selected, red for enemies in sight. A child drawn behind
## its owner, using the picture's height image (sprites/<name>_h.png) and
## scripts/troop_outline.gdshader, so it fits any baked picture. The owner places it as it draws.

const OWN := Color(1.0, 1.0, 1.0, 0.9)
const SELECTED := Color(0.3, 1.0, 0.35, 1.0)
const ENEMY := Color(1.0, 0.2, 0.14, 1.0)
const REACH := 4.0  # map units of room round the picture for the line

static var enabled := false
static var _mat: ShaderMaterial

var tex: Texture2D
var rect := Rect2()
var color := OWN
var bent: ArrayMesh = null


## Reads the saved option (or --outlines=1 / ?outlines=1).
static func load_option() -> void:
	enabled = Settings.on("outlines", false)


static func make(owner: Node2D) -> TroopOutline:
	if _mat == null:
		_mat = ShaderMaterial.new()
		_mat.shader = load("res://scripts/troop_outline.gdshader")
	var o := TroopOutline.new()
	o.material = _mat
	o.show_behind_parent = true
	o.visible = false
	o.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	owner.add_child(o)
	return o


## Whether unit s gets an outline now. (The Muster screen's previews aren't on the battlefield.)
static func shows(s: Soldier) -> bool:
	return enabled and s.is_alive() and s.get_parent() == s.main.units_layer


static func color_for(s: Soldier) -> Color:
	if s.squad.selected:
		return SELECTED
	return OWN if s.team == s.main.player_team else ENEMY


## Outlines the picture `name`, drawn over r, at pos / angle / scale (on_grid: bent, a crawling man).
func place(name: String, r: Rect2, col: Color, pos: Vector2, angle: float, scl := Vector2.ONE, on_grid: ArrayMesh = null) -> void:
	var t := SunShadow.height_tex(name)
	visible = t != null
	position = pos
	rotation = angle
	scale = scl
	if t != tex or r != rect or col != color or on_grid != bent:
		bent = on_grid
		tex = t
		rect = r
		color = col
		queue_redraw()


func _draw() -> void:
	if tex == null:
		return
	if bent != null:
		draw_mesh(bent, tex, Transform2D(), color)
		return
	var r := rect.grow(REACH)
	var origin := rect.position - Vector2(SunShadow.PAD, SunShadow.PAD)
	draw_texture_rect_region(tex, r, Rect2((r.position - origin) / SunShadow.UPP, r.size / SunShadow.UPP), color)
