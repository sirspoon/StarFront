class_name SunShadow
extends Node2D
## The sun shadow of a baked sprite (soldier, hull or turret): a child drawn behind its owner,
## using the sprite's height image (sprites/<name>_h.png) and scripts/sun_shadow.gdshader.
## The owner moves and turns it with place(); it only redraws when the image or the side the
## shadow falls on (relative to the image) changes.

const PAD := 30.0   # map units of clear space round each height image (bake.py SHADOW_PAD)
const UPP := 0.4    # map units a pixel (bake.py SHADOW_UPP)
const SUN := Vector2(0.65, 0.76)
const SLOPE := 1.1
const STEP := 1.5   # units of height between the shader's samples
const MAX_TALL := 27.0  # the tallest shadow the shader casts (18 samples)

static var _mat: ShaderMaterial
static var _cache := {}
static var _talls := {}  # how tall the images from add_height are
static var enabled := true

var tex: Texture2D
var rect := Rect2()   # where the sprite itself is drawn, in this node's frame
var hscale := 1.0     # height multiplier (men are drawn bigger than life next to the vehicles)
var _drawn_key := ""
var _bent: ArrayMesh = null
var _tall := MAX_TALL  # how tall the tallest part of this image stands, as drawn


static func height_tex(name: String) -> Texture2D:
	if not _cache.has(name):
		var path := "res://sprites/%s_h.png" % name
		_cache[name] = load(path) if ResourceLoader.exists(path) else null
	return _cache[name]


static func has_height(name: String) -> bool:
	return _cache.has(name)


## Adds a height image made while playing (a damaged hull's), as tall as the picture `like`.
static func add_height(name: String, like: String, t: Texture2D) -> void:
	_cache[name] = t
	_talls[name] = SpriteHeights.TALLEST.get(like, MAX_TALL)


static func make(owner: Node2D, behind := true) -> SunShadow:
	if not enabled or "--no-sun-shadows" in OS.get_cmdline_user_args() or not Settings.on("sunshadows", true):
		return null
	if _mat == null:
		_mat = ShaderMaterial.new()
		_mat.shader = load("res://scripts/sun_shadow.gdshader")
	var s := SunShadow.new()
	s.material = _mat
	s.show_behind_parent = behind
	s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	owner.add_child(s)
	return s


## Shows the shadow of `name`'s height image (none if ""), drawn over rect, at pos / angle / scale;
## `bent`: on this grid instead (a crawling man, see Crawl).
func place(name: String, r: Rect2, pos: Vector2, angle: float, scl := Vector2.ONE, hs := 1.0, bent: ArrayMesh = null) -> void:
	position = pos
	rotation = angle
	scale = scl
	var t := height_tex(name) if name != "" else null
	# the quad only reaches out on the side away from the sun (see _draw), so that's in the key
	var dir := SUN.rotated(-angle)
	var key := "%s|%s|%d%d|%s|%.2f" % [name, r, int(dir.x > 0), int(dir.y > 0), scl, hs]
	tex = t
	_tall = minf(MAX_TALL, _talls.get(name, SpriteHeights.TALLEST.get(name, MAX_TALL)) * hs) if t != null else 0.0
	rect = r
	hscale = hs
	if key != _drawn_key or bent != _bent:
		_bent = bent
		_drawn_key = key
		queue_redraw()


func _draw() -> void:
	if tex == null:
		return
	if _bent != null:
		draw_mesh(_bent, tex, Transform2D(), Color(hscale, _tall / 32.0, 1, 1))
		return
	var reach := minf(_tall * SLOPE + 1.0, PAD)  # the longest shadow there can be
	var dir := SUN.rotated(-rotation)  # (owners are never turned themselves: they turn what they draw)
	var r := rect.grow(1.5)
	if dir.x > 0.0:
		r.size.x += absf(dir.x) * reach
	else:
		r = r.grow_side(SIDE_LEFT, absf(dir.x) * reach)
	if dir.y > 0.0:
		r.size.y += absf(dir.y) * reach
	else:
		r = r.grow_side(SIDE_TOP, absf(dir.y) * reach)
	# the matching part of the padded image
	var origin := rect.position - Vector2(PAD, PAD)
	var src := Rect2((r.position - origin) / UPP, r.size / UPP)
	draw_texture_rect_region(tex, r, src, Color(hscale, _tall / 32.0, 1, 1))
