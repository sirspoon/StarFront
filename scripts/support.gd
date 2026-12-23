class_name Support
extends Node2D
## Support from above, called with the Support button and a line drawn on the map (`StrikePath`):
## - the Legion's Kestrel gunship: a strafing run straight down the line a few seconds after
##   the call, cannon fire and rockets raking it (5 a battle, 60 s apart);
## - the Sworn's Oathfall bombardment: ten seconds after the call, a row of tungsten rods from
##   orbit lands along the line, which can bend any way it's drawn, each a huge blast that leaves a molten scar (3 a battle, 90 s apart).
##   For 20 s the scar burns any man on it, of either side: men get off it, and paths go round
##   it (`BattleMap.hot`). Then it cools to black glass that stays. Vehicles can cross it.
## Both hit whoever is there, friend or foe. The computer calls them on knots of the enemy,
## clear of its own men. Strikes on the way are marked on the map for both sides.
## A strike is dozens of blasts in a second or so, so they share: one light runs along the line
## with the hits (not one each), one more glows over the whole scar, and the scar is
## one strip of a picture (tools/make_molten.py) drawn twice: the crust, then the heat in it.

const KINDS := {
	"gunship": {"name": "Kestrel gunship", "uses": 5, "cooldown": 60.0, "first": 40.0, "delay": 4.0, "max_len": 440.0,
		"cannon": {"blast": 20.0, "dmg": 2, "ap": 0.65, "pen": 5, "vdmg": 2, "wall": 14.0, "supp": 30.0},
		"rocket": {"blast": 30.0, "dmg": 3, "ap": 0.7, "pen": 7, "vdmg": 3, "wall": 55.0, "supp": 45.0}},
	"orbital": {"name": "Oathfall bombardment", "uses": 3, "cooldown": 90.0, "first": 60.0, "delay": 10.0, "max_len": 380.0,
		"rods": 8, "rod": {"blast": 46.0, "dmg": 4, "ap": 0.95, "pen": 10, "vdmg": 8, "wall": 220.0, "supp": 70.0}},
}
const GUNSHIP_SPEED := 340.0
const HOT := 20.0      # seconds a scar burns men who stand on it
const COOLING := 34.0  # ...and until the last dull glow has gone
const HOT_REACH := 28.0  # how far from its middle line it burns
const BURN := 1.2      # wounds a second on fresh molten ground (armour helps some)
const BURN_ON := 0.35  # the share of that which sets him alight, to go on burning once he is off it
const ROD_FALL := 0.25  # seconds a rod is seen streaking straight down before it hits

var main: Node
var kind := ["gunship", "orbital"]  # per team
var left := [0, 0]                  # calls left
var wait := [0.0, 0.0]              # seconds until the next is ready
var strikes: Array = []             # called: {team, kind, path, t (s since called)}
var molten: Array = []              # scars: {path, len (as far as the rods have landed), t (s since the last), from (0-1, where on the strip)}
var planes: Array = []              # gunships in flight: {from, dir, s, len, lead, a, team, gun_t, rockets}
var kestrels: Array = []            # each side's gunship, made once (hidden when it isn't flying)
var falling: Array = []             # rods on the way down: {pos, along (its distance down the path), t, team, scar}
var kills := [0, 0]                 # test aid: men killed by each side's support
var ai_think := 0.0
var hit_lights: Array = []          # per team: the light that follows a strike's hits down the line
var hit_e := [0.0, 0.0]             # and how bright it is now
var glow_lights: Array = []         # per team: the glow over its latest scar
var glow_t := [99.0, 99.0]          # and how long that has been cooling
var crust: Scars
var glow: Scars
var haze: Haze  # null on phones
var white: Texture2D
const HAZE_Z := 7
var burn_t := 0.0
var burnt := [0, 0]                 # test aid: men killed by the molten ground each side made
var reroute: Array = []             # men still to look for a way round new molten ground


var sky: SkyLayer


class SkyLayer:
	extends Node2D
	var sup: Support

	func _draw() -> void:
		sup.draw_sky(self)


## The molten scars: the crust (lit like the ground), or the heat glowing in it. Each is one stretch
## of a strip that repeats along its length, bent along its path and growing down it as the rods land.
class Scars:
	extends Node2D
	const LONG := 480.0  # map units the strip covers before it repeats
	const WIDE := 120.0
	var sup: Support
	var tex: Texture2D
	var hot := false

	func _draw() -> void:
		for mo in sup.molten:
			var heat := sup.heat_shown(mo.t)
			if hot and heat <= 0.0:
				continue
			var shape := Support.strip_of(mo, WIDE * 0.5)
			if not shape.has("on_picture"):
				shape.on_picture = PackedVector2Array()
				shape.crust_colors = PackedColorArray()
				var share: float = (mo.len + WIDE) / LONG
				for i in shape.uvs.size():
					var uv: Vector2 = shape.uvs[i]
					shape.on_picture.append(Vector2(mo.from + uv.x / LONG, uv.y))
					# (the crust's lighting has to know which way the picture is turned)
					shape.crust_colors.append(Color(shape.headings[i].x, mo.from, share, shape.headings[i].y))
			var colors: PackedColorArray = shape.crust_colors
			if hot:
				colors = PackedColorArray()
				colors.resize(shape.points.size())
				colors.fill(Color(heat, mo.from, (mo.len + WIDE) / LONG, clampf(1.0 - float(mo.t) / 0.5, 0.0, 1.0)))
			Support.draw_strip(self, mo, shape, shape.on_picture, colors, tex)


## The Legion's Kestrel gunship: baked pictures (tools/sprites/aircraft.py) of the craft and its two
## lift fans, which turn under the open rings in its wings, its soft shadow on the ground far below,
## and the glow of its nozzles and guns. Only the moonlight falls on it: the fires and flashes
## under it would light it as if it lay on the ground.
class Kestrel:
	extends Node2D
	const UPP := 0.25  # map units a pixel
	const SHADOW_PAD := 8.0
	const SIZE := Vector2(120, 112)
	const FANS := [Vector2(-1, -24), Vector2(-1, 24)]
	const NOZZLES := [Vector2(-26, -8.6), Vector2(-26, 8.6)]
	const GUNS := [Vector2(32, -12.8), Vector2(55, 5.2), Vector2(32, 12.8)]
	const PODS := [Vector2(18, -36.5), Vector2(18, 36.5), Vector2(13, -42.2), Vector2(13, 42.2)]
	const SHADOW_FALL := Vector2(45, 53)  # how far off its shadow lies (the way SunShadow.SUN falls)
	var shadow: Sprite2D
	var fans: Array = []
	var glow: Node2D
	var spot: GradientTexture2D  # a soft round glow
	var t := 0.0
	var shots := 0     # which gun (and which pod) fires next
	var rockets := 0
	var flash_at := Vector2.ZERO
	var flash := 0.0   # what's left of the last shot's flash, 1 to 0
	var flash_size := 1.0

	func _init() -> void:
		z_as_relative = false
		z_index = 30
		visible = false
		shadow = _sprite(preload("res://sprites/kestrel_shadow.png"), UPP * 2.0)
		shadow.modulate = Color(1, 1, 1, 0.55)
		shadow.z_as_relative = false
		shadow.z_index = 4  # on the ground and the roofs, under the smoke and flashes
		for f in FANS:
			var fan := _sprite(preload("res://sprites/kestrel_rotor.png"), UPP)
			fan.position = f
			fans.append(fan)
		var pic := CanvasTexture.new()
		pic.diffuse_texture = preload("res://sprites/kestrel.png")
		pic.normal_texture = preload("res://sprites/kestrel_n.png")
		_sprite(pic, UPP)
		var grad := Gradient.new()
		grad.offsets = PackedFloat32Array([0.0, 0.35, 1.0])
		grad.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0.35), Color(1, 1, 1, 0)])
		spot = GradientTexture2D.new()
		spot.gradient = grad
		spot.fill = GradientTexture2D.FILL_RADIAL
		spot.fill_from = Vector2(0.5, 0.5)
		spot.fill_to = Vector2(1.0, 0.5)
		glow = Node2D.new()
		var mat := CanvasItemMaterial.new()
		mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
		glow.material = mat
		glow.draw.connect(_draw_glow)
		add_child(glow)

	func _sprite(tex: Texture2D, upp: float) -> Sprite2D:
		var s := Sprite2D.new()
		s.texture = tex
		s.scale = Vector2(upp, upp)
		s.light_mask = 2
		s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		add_child(s)
		return s

	## Moves it to pos on heading dir, with a slight sway as it's thrown about by the air and its guns.
	func fly(pos: Vector2, dir: Vector2, dt: float) -> void:
		t += dt
		visible = true
		position = pos + dir.orthogonal() * sin(t * 2.3) * 1.6
		rotation = dir.angle() + sin(t * 1.7 + 1.0) * 0.014
		shadow.position = SHADOW_FALL.rotated(-rotation)
		fans[0].rotation = t * 17.0
		fans[1].rotation = -t * 17.0
		flash = maxf(0.0, flash - dt * 18.0)
		glow.queue_redraw()

	## The next gun (or rocket pod) fires: where its muzzle is on the map.
	func fire(rocket: bool) -> Vector2:
		if rocket:
			flash_at = PODS[rockets % PODS.size()]
			rockets += 1
		else:
			flash_at = GUNS[shots % GUNS.size()]
			shots += 1
		flash = 1.0
		flash_size = 1.7 if rocket else randf_range(0.8, 1.2)
		return to_global(flash_at)

	func _spot(c: Vector2, size: Vector2, col: Color) -> void:
		glow.draw_texture_rect(spot, Rect2(c - size * 0.5, size), false, col)

	func _draw_glow() -> void:
		for i in NOZZLES.size():
			var n: Vector2 = NOZZLES[i]
			var f := 0.85 + 0.15 * sin(t * 61.0 + i * 2.0) * sin(t * 37.0 + i)
			_spot(n - Vector2(7, 0), Vector2(30 * f, 7), Color(1.0, 0.36, 0.1, 0.5))
			_spot(n - Vector2(1, 0), Vector2(9, 4.5), Color(1.0, 0.7, 0.4, 0.6 * f))
		if flash > 0.0:
			_spot(flash_at + Vector2(5, 0) * flash_size, Vector2(22, 9) * flash_size, Color(1.0, 0.62, 0.25, 0.9 * flash))
			_spot(flash_at + Vector2(2, 0), Vector2(8, 6) * flash_size, Color(1.0, 0.95, 0.8, flash))


## The air shimmering over scars still hot, above the men (scripts/heat_haze.gdshader). It bends a copy
## of what's drawn below it; the screen is only copied while a hot scar is in view.
class Haze:
	extends Node2D
	const TIME := 14.0  # seconds it lasts
	const ROOM := 46.0  # how far past the scar's middle line it reaches
	var sup: Support
	var copy: BackBufferCopy

	func _draw() -> void:
		for mo in sup.molten:
			var k := strength(mo)
			if k > 0.0:
				var shape := Support.strip_of(mo, ROOM)
				var long: float = mo.len + ROOM * 2.0
				if not shape.has("whole"):
					shape.whole = PackedVector2Array()
					for uv in shape.uvs:
						shape.whole.append(Vector2(uv.x / long, uv.y))
				var colors := PackedColorArray()
				colors.resize(shape.points.size())
				colors.fill(Color(k, long / (ROOM * 2.0), 0.0))
				Support.draw_strip(self, mo, shape, shape.whole, colors, sup.white)

	static func strength(mo: Dictionary) -> float:
		return clampf(1.0 - float(mo.t) / TIME, 0.0, 1.0)

	func refresh() -> void:
		var area := Rect2()
		for mo in sup.molten:
			if strength(mo) > 0.0:
				var r := mo.path.bounds(mo.len).grow(ROOM * 1.5) as Rect2
				area = r if area.size == Vector2.ZERO else area.merge(r)
		var view: Vector2 = get_viewport_rect().size / sup.main.camera.zoom
		area = area.intersection(Rect2(sup.main.camera.get_screen_center_position() - view * 0.5, view))
		var on := area.size.x > 0.0 and area.size.y > 0.0
		visible = on
		copy.visible = on
		if on:
			material.set_shader_parameter("zoom", sup.main.camera.zoom.x)
			queue_redraw()


## A new scar along a path, from the first rod to land on.
static func new_scar(path: StrikePath) -> Dictionary:
	return {"path": path, "len": 0.0, "t": 0.0, "from": randf(), "scale": 1.0, "strips": {}}


## The strip a scar is drawn on, `half` to each side: cut again only when another rod has landed.
static func strip_of(mo: Dictionary, half: float) -> Dictionary:
	var cut: Dictionary = mo.strips.get(half, {})
	if cut.is_empty() or cut.len != mo.len:
		cut = mo.path.strip(mo.len, half)
		cut.len = mo.len
		mo.strips[half] = cut
	return cut


static func draw_strip(ci: CanvasItem, mo: Dictionary, shape: Dictionary, uvs: PackedVector2Array, colors: PackedColorArray, tex: Texture2D) -> void:
	var at: Vector2 = mo.path.points[0]
	ci.draw_set_transform(at - at * float(mo.scale), 0.0, Vector2.ONE * float(mo.scale))
	RenderingServer.canvas_item_add_triangle_array(ci.get_canvas_item(), shape.triangles, shape.points, colors, uvs,
			PackedInt32Array(), PackedFloat32Array(), tex.get_rid())
	ci.draw_set_transform(Vector2.ZERO)


func setup(m: Node) -> void:
	main = m
	z_index = -4  # the molten ground: on the ground, under the men
	sky = SkyLayer.new()
	sky.sup = self
	sky.z_as_relative = false
	sky.z_index = 30
	if main.map_view.enabled:
		if main._dot_tex == null:
			main._dot_tex = main._soft_dot(64)  # the explosions' puffs use it (see Effects)
		var pic := CanvasTexture.new()
		pic.diffuse_texture = preload("res://sprites/molten.png")
		pic.normal_texture = preload("res://sprites/molten_n.png")
		var heat := preload("res://sprites/molten_heat.png")
		crust = _scars(pic, preload("res://scripts/molten.gdshader"))
		crust.material.set_shader_parameter("heat_tex", heat)
		glow = _scars(heat, preload("res://scripts/molten_glow.gdshader"))
		glow.hot = true
		if not main.phone:  # (copying the screen is dear on a phone)
			_make_haze()
	add_child(sky)
	for t in 2:
		var k := Kestrel.new()
		add_child(k)
		kestrels.append(k)
	_arm()


func _make_haze() -> void:
	white = PlaceholderTexture2D.new()
	white.size = Vector2.ONE
	var copy := BackBufferCopy.new()
	copy.copy_mode = BackBufferCopy.COPY_MODE_VIEWPORT  # (copying just a part comes out black in Compatibility)
	copy.z_as_relative = false
	copy.z_index = HAZE_Z
	add_child(copy)
	haze = Haze.new()
	haze.sup = self
	haze.copy = copy
	haze.z_as_relative = false
	haze.z_index = HAZE_Z
	haze.material = ShaderMaterial.new()
	haze.material.shader = preload("res://scripts/heat_haze.gdshader")
	add_child(haze)
	haze.hide()
	copy.hide()


func _scars(tex: Texture2D, shader: Shader) -> Scars:
	var c := Scars.new()
	var mat := ShaderMaterial.new()
	mat.shader = shader
	c.material = mat
	c.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	c.sup = self
	c.tex = tex
	c.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	add_child(c)
	return c


## The strikes' lights, two to a side, made once and kept.
func _make_lights() -> void:
	if not hit_lights.is_empty():
		return
	for t in 2:
		for list in [hit_lights, glow_lights]:
			var l := PointLight2D.new()
			l.texture = main.light_fx.tex
			l.enabled = false
			main.light_fx.add_child(l)
			list.append(l)
		var hl: PointLight2D = hit_lights[t]
		hl.color = Color(1.0, 0.68, 0.38)
		hl.height = 50.0
		hl.shadow_filter = Light2D.SHADOW_FILTER_PCF5
		hl.shadow_color = Color(0, 0, 0, 0.75)
		hl.shadow_enabled = main.light_fx.shadows_ok
		glow_lights[t].color = Color(1.0, 0.4, 0.13)
		glow_lights[t].height = 14.0


## A strike's hit lights up the ground: the side's one strike light jumps to it and flares again.
func _light_hit(team: int, p: Vector2, energy: float, radius: float) -> void:
	if not main.light_fx.enabled_fx or main.light_fx.tex == null or not main.effects_visible_at(p):
		return
	if hit_lights.is_empty():
		_make_lights()
	var l: PointLight2D = hit_lights[team]
	l.position = p
	l.texture_scale = radius / 128.0
	# (a hit on a wall would be shut in by the wall's own shadow shape, lighting one square of it)
	l.shadow_enabled = main.light_fx.shadows_ok and not main.map.is_wall(main.map.get_t(main.map.cell_of(p)))
	hit_e[team] = maxf(hit_e[team], energy)
	l.energy = main.light_fx.boosted(hit_e[team])
	l.enabled = true


func _fade_lights(dt: float) -> void:
	for t in hit_lights.size():
		hit_e[t] = move_toward(hit_e[t] * exp(-3.5 * dt), 0.0, dt * 0.3)
		hit_lights[t].enabled = hit_e[t] > 0.0
		hit_lights[t].energy = main.light_fx.boosted(hit_e[t])
		glow_t[t] += dt
		var heat := maxf(0.0, 1.0 - glow_t[t] / 16.0)
		glow_lights[t].enabled = heat > 0.0
		glow_lights[t].energy = main.light_fx.boosted(1.7 * heat)


var _armed_for := ""


## Each side's support, by its faction (set when the battle starts, so read then).
func _arm() -> void:
	var key := "%s-%s" % [main.factions[0], main.factions[1]]
	if key == _armed_for:
		return
	_armed_for = key
	for t in 2:
		kind[t] = "orbital" if main.factions[t] == "sworn" else "gunship"
		left[t] = KINDS[kind[t]].uses
		wait[t] = KINDS[kind[t]].first


func info(team: int) -> Dictionary:
	return KINDS[kind[team]]


func ready_for(team: int) -> bool:
	return left[team] > 0 and wait[team] <= 0.0 and not strikes.any(func(s): return s.team == team)


## Where a side's strike would go along a drawn track: the rods follow its bends, the gunship flies
## straight from one end to the other. Neither goes further than its longest.
func path_for(team: int, track: PackedVector2Array) -> StrikePath:
	return StrikePath.from_track(track, info(team).max_len, kind[team] == "orbital")


## The player (or the computer) calls a strike along a track drawn on the map.
func call_strike(team: int, track: PackedVector2Array) -> String:
	if not ready_for(team):
		return ""
	var k: Dictionary = info(team)
	left[team] -= 1
	wait[team] = k.cooldown
	strikes.append({"team": team, "kind": kind[team], "path": path_for(team, track), "t": 0.0})
	main.sfx.play("smoke", track[0], -8.0, 0.1)  # (the signal flare)
	return "%s inbound, %d s!" % [k.name, int(k.delay)]


var warm := 0  # frames of warming up done


## The graphics card builds each new kind of drawing the first time it's asked for, which stalled
## the first strike of a battle for a moment. So while the battle is being set up, draw a speck of
## a scar under a faint strike light in the middle of the view.
func _warm_up() -> void:
	if crust == null or warm > 4 or not main.map_view.ready_drawn:
		return
	warm += 1
	var at: Vector2 = main.camera.get_screen_center_position()
	var k: Kestrel = kestrels[0]
	k.fly(at, Vector2.RIGHT, 0.0)
	k.scale = Vector2(0.01, 0.01)
	k.shadow.position = Vector2.ZERO
	if warm == 1:
		var speck := new_scar(StrikePath.new([at, at + Vector2(24.0, 0)]))
		speck.t = COOLING * 0.9
		speck.scale = 0.01
		molten.append(speck)
		if main.light_fx.enabled_fx and main.light_fx.tex != null:
			_make_lights()
			for l in [hit_lights[0], glow_lights[0]]:
				l.position = at
				l.energy = 0.02
				l.enabled = true
	elif warm == 5:
		k.visible = false
		k.scale = Vector2.ONE
		molten = molten.filter(func(mo): return mo.scale == 1.0)
		for l in hit_lights + glow_lights:
			l.enabled = false
	crust.queue_redraw()
	glow.queue_redraw()
	if haze != null:
		haze.refresh()


func _process(dt: float) -> void:
	_warm_up()
	if main.paused or not main.started or main.over or main.deploying:
		return
	if main.time < 1.0:
		_arm()
	for t in 2:
		if left[t] > 0:
			wait[t] = maxf(0.0, wait[t] - dt)
	for s in strikes.duplicate():
		s.t += dt
		if s.t >= info(s.team).delay:
			strikes.erase(s)
			if s.kind == "gunship":
				_launch_gunship(s)
			else:
				_drop_rods(s)
	_fly(dt)
	for r in falling.duplicate():
		r.t -= dt
		if r.t <= 0.0:
			falling.erase(r)
			_rod_lands(r)
	var cooling := false
	for mo in molten:
		cooling = cooling or mo.t <= COOLING
		mo.t += dt
	if cooling and crust != null:
		crust.queue_redraw()
		glow.queue_redraw()
	if haze != null and warm > 4 and (cooling or haze.visible):
		haze.refresh()
	_burn(dt)
	if warm > 4:
		_fade_lights(dt)
	ai_think -= dt
	if ai_think <= 0.0:
		ai_think = 3.0
		for t in 2:
			if main.ai_controls(t) and ready_for(t):
				_ai_call(t)
	sky.queue_redraw()


# ---------------------------------------------------------------- the gunship

func _launch_gunship(s: Dictionary) -> void:
	var a: Vector2 = s.path.at(0.0)
	var dir: Vector2 = s.path.heading(0.0)
	var lead := 650.0
	planes.append({"from": a - dir * lead, "dir": dir, "s": 0.0, "len": s.path.length, "lead": lead,
			"a": a, "team": s.team, "gun_t": 0.0, "rockets": [0.08, 0.2, 0.32, 0.44, 0.56, 0.68, 0.8, 0.92]})
	main.sfx.play("engine_rev", a, 6.0, 0.05)


func _fly(dt: float) -> void:
	var k: Dictionary = KINDS.gunship
	for p in planes.duplicate():
		p.s += GUNSHIP_SPEED * dt
		var pos: Vector2 = p.from + p.dir * p.s
		var craft: Kestrel = kestrels[p.team]
		craft.fly(pos, p.dir, dt)
		# it fires on the line ahead of it: the rounds land a little in front of the nose
		var along: float = p.s - p.lead + 110.0
		if along >= 0.0 and along <= p.len:
			p.gun_t -= dt
			if p.gun_t <= 0.0:
				p.gun_t = 0.03
				var hit: Vector2 = p.a + p.dir * along + p.dir.orthogonal() * randf_range(-14, 14) + p.dir * randf_range(-10, 10)
				main.effects.tracer(craft.fire(false), hit, Color(1.0, 0.8, 0.45), 2.0)
				_hit(hit, k.cannon, p.team)
				_light_hit(p.team, hit, 1.5, 170.0)
				if randi() % 3 == 0:
					main.sfx.play("rotor", hit, -2.0, 0.1)
			for r in p.rockets.duplicate():
				if along >= r * p.len:
					p.rockets.erase(r)
					var hit: Vector2 = p.a + p.dir * along + p.dir.orthogonal() * randf_range(-10, 10)
					main.effects.tracer(craft.fire(true), hit, Color(1.0, 0.6, 0.3), 3.0)
					_hit(hit, k.rocket, p.team)
					_light_hit(p.team, hit, 2.6, 190.0)
		if p.s > p.lead * 2.0 + p.len:
			planes.erase(p)
			craft.visible = false


# ---------------------------------------------------------------- the bombardment

func _drop_rods(s: Dictionary) -> void:
	var k: Dictionary = KINDS.orbital
	var n: int = k.rods
	# evenly spaced from one end of the line to the other (a short line packs them close), and
	# they walk down it fast, one after another
	var path: StrikePath = s.path
	var scar := new_scar(path)
	for i in n:
		var along := path.length * i / maxf(1.0, n - 1)
		falling.append({"pos": path.at(along), "along": along, "t": ROD_FALL + 0.09 * i, "team": s.team, "scar": scar})
	if main.light_fx.enabled_fx and main.light_fx.tex != null and main.map_view.enabled:
		# one long glow laid over the whole scar, lit when the first rod lands
		if glow_lights.is_empty():
			_make_lights()
		var gl: PointLight2D = glow_lights[s.team]
		var way := path.points[-1] - path.points[0]  # turned to lie along it, and wide enough for its bends
		var angle := way.angle() if way.length() > path.length * 0.3 else 0.0
		var box := Rect2(path.points[0].rotated(-angle), Vector2.ZERO)
		for q in path.points:
			box = box.expand(q.rotated(-angle))
		gl.position = box.get_center().rotated(angle)
		gl.rotation = angle
		gl.scale = (box.size * 0.5 + Vector2(80.0, 95.0)) / 128.0


func _rod_lands(r: Dictionary) -> void:
	var p: Vector2 = r.pos
	_hit(p, KINDS.orbital.rod, r.team)
	main.shake(p, 9.0)
	main.sfx.play("explosion_big", p, 6.0, 0.05)
	if main.effects_visible_at(p):
		main.effects.debris(p, 18)
	_light_hit(r.team, p, 3.4, 300.0)
	var scar: Dictionary = r.scar
	if not molten.has(scar):
		molten.append(scar)
	var before: float = scar.len
	scar.len = r.along
	scar.t = 0.0
	_heat_ground(scar, r.team, before)
	glow_t[r.team] = 0.0


# ---------------------------------------------------------------- molten ground

## How brightly a scar glows t seconds after its last rod: bright while it burns, a dull red by
## the time it's safe, then dark.
func heat_shown(t: float) -> float:
	if t < HOT:
		return lerpf(1.0, 0.2, pow(t / HOT, 0.9))
	return 0.2 * clampf(1.0 - (t - HOT) / (COOLING - HOT), 0.0, 1.0)


## The cells under the scar burn from now on: those from `before` along it, as far as the rods have landed.
func _heat_ground(scar: Dictionary, team: int, before := 0.0) -> void:
	scar.team = team
	var way: PackedVector2Array = scar.path.stretch(before, scar.len)
	var fresh: Array = []
	for i in range(1, way.size()):
		var r := Rect2(way[i - 1], Vector2.ZERO).expand(way[i]).grow(HOT_REACH)
		var from := main.map.cell_of(r.position) as Vector2i
		var to := main.map.cell_of(r.end) as Vector2i
		for x in range(from.x, to.x + 1):
			for y in range(from.y, to.y + 1):
				var c := Vector2i(x, y)
				var p: Vector2 = main.map.center_of(c)
				if main.map.in_bounds(c) and Geometry2D.get_closest_point_to_segment(p, way[i - 1], way[i]).distance_to(p) <= HOT_REACH:
					if not main.map.hot.has(c):
						fresh.append(c)
					main.map.hot[c] = scar
	if not fresh.is_empty():
		main.map.refresh_heat(fresh)
		reroute = main.soldiers.filter(func(s): return s.is_alive() and not s.is_vehicle)


## Men on molten ground are burnt, less as it cools, and get off it; scars gone cold let go of
## their ground. Vehicles' tracks and hulls keep it off their crews.
func _burn(dt: float) -> void:
	if main.map.hot.is_empty():
		return
	for i in mini(4, reroute.size()):  # a few a frame: a path takes a moment to find
		var m: Soldier = reroute.pop_back()
		if is_instance_valid(m) and m.is_alive():
			m.avoid_heat()
	burn_t -= dt
	if burn_t > 0.0:
		return
	burn_t = 0.5
	for s in main.soldiers:
		if not s.is_alive() or s.is_vehicle or not s.on_hot_ground():
			continue
		var scar: Dictionary = main.map.hot[main.map.cell_of(s.position)]
		if s.path_i >= s.path.size():
			s.avoid_heat()
		s.morale -= 2.0 * s.nerve
		var dose := BURN * 0.5 * (1.0 - 0.6 * float(scar.t) / HOT) * (1.0 - 0.5 * float(s.data.armor))
		main.record.strike = scar.team
		s.scorch(dose * (1.0 - BURN_ON), null)
		main.record.strike = -1
		if s.is_alive():
			s.set_alight(dose * BURN_ON, null, scar.team)
		else:
			count_burnt(scar.team)
	for mo in molten:
		if mo.t >= HOT and mo.has("team"):
			mo.erase("team")
			var cold: Array = main.map.hot.keys().filter(func(c): return is_same(main.map.hot[c], mo))
			for c in cold:
				main.map.hot.erase(c)
			main.map.refresh_heat(cold)


## A man has died of a strike's molten ground, on it or of the fire he carried off it.
func count_burnt(team: int) -> void:
	kills[team] += 1
	burnt[team] += 1


## A strike's blast: men and walls (the usual burst), and vehicles caught in it (from above:
## the thin top and rear armour).
func _hit(at: Vector2, w: Dictionary, team: int) -> void:
	var before := 0
	for o in main.soldiers:
		if o.is_alive():
			before += 1
	main.record.strike = team
	main._blast(at, w, null, main.effects_visible_at(at), true)
	for v in main.soldiers:
		if v.is_vehicle and v.is_alive() and v.position.distance_to(at) < float(w.blast) * 0.5 + v.radius:
			v.receive_hit(w, v.position - Vector2.from_angle(v.facing) * 20.0, null)
	main.record.strike = -1
	var after := 0
	for o in main.soldiers:
		if o.is_alive():
			after += 1
	kills[team] += before - after


# ---------------------------------------------------------------- the computer's calls

func _ai_call(team: int) -> void:
	var best_c := Vector2.ZERO
	var best_n := 0
	for e in main.soldiers:
		if e.team == team or not e.is_alive() or e.is_vehicle or not e.seen_by[team] or e.state == Soldier.State.EMBARKED:
			continue
		var n := 0
		var c := Vector2.ZERO
		for o in main.soldiers:
			if o.team == e.team and o.is_alive() and not o.is_vehicle and o.position.distance_to(e.position) < 90.0:
				n += 1
				c += o.position
		if n > best_n:
			best_n = n
			best_c = c / n
	if best_n < 4:
		return
	# along the enemy's line (roughly north-south), short enough to stay clear of our own men
	var half: float = info(team).max_len * 0.4
	var a := best_c - Vector2(0, half)
	var b := best_c + Vector2(0, half)
	for o in main.soldiers:
		if o.team == team and o.is_alive() and Geometry2D.get_closest_point_to_segment(o.position, a, b).distance_to(o.position) < 110.0:
			return  # too close to our own
	call_strike(team, [a, b])


# ---------------------------------------------------------------- drawing

## Above everything (roofs included): strikes on the way, rods falling. (The gunships
## are their own nodes, above this.)
func draw_sky(ci: CanvasItem) -> void:
	var z: float = 1.0 / main.camera.zoom.x
	var now: float = main.time
	# strikes on the way: marked for both sides (red), with a countdown
	for s in strikes:
		var k: Dictionary = info(s.team)
		var left_t: float = k.delay - s.t
		var pulse := 0.5 + 0.5 * sin(now * 8.0)
		var col := Color(1.0, 0.25, 0.15, 0.45 + 0.35 * pulse)
		s.path.draw_dashed_on(ci, col, 3.0 * z, 12.0 * z)
		for e in [s.path.at(0.0), s.path.at(s.path.length)]:
			ci.draw_arc(e, 10.0 * z, 0, TAU, 20, col, 2.0 * z)
		var mid: Vector2 = s.path.at(s.path.length * 0.5)
		ci.draw_string(ThemeDB.fallback_font, mid + Vector2(-10, -14) * z, "%d" % ceili(left_t), HORIZONTAL_ALIGNMENT_CENTER, -1, int(16 * z), col)
	# rods streaking down: a white-hot line out of the sky onto the spot
	for r in falling:
		var f := clampf(1.0 - r.t / ROD_FALL, 0.0, 1.0)
		if f <= 0.0:
			continue
		# straight down out of the sky: the white-hot streak shortens onto the spot as it comes in
		var top: Vector2 = r.pos - Vector2(0, 520.0 * (1.0 - f) + 18.0)
		ci.draw_line(top, r.pos, Color(1.0, 0.6, 0.25, 0.35), 14.0 * z)
		ci.draw_line(top, r.pos, Color(1.0, 0.97, 0.88, 0.95), 4.0 * z)
		ci.draw_circle(r.pos, (5.0 + 22.0 * f) * z, Color(1.0, 0.9, 0.6, 0.3 * f))
