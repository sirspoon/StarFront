class_name Smoke
extends Node2D
## All the smoke and dust on the battlefield: grenade screens, burning wrecks, fires, chimneys and
## shell bursts. Every puff drifts on the one wind (Smoke.wind), spreading and thinning as it goes.
## They share one picture and one node, so however much there is, it's one batch to draw.
##
## The lights in the scene must not fall on it: dozens of see-through puffs lie over each other and
## each would add the light again, which turned smoke near a fire into a white glare. Instead it is
## unshaded, and each puff takes a little colour from the fires near it, up to a limit (_glow_at).

const TEX := preload("res://sprites/smoke.png")  # tools/make_smoke.py: four puffs in a row
const CELL := 128.0
const WIND_SPEED := 10.0  # map units a second

## rate: puffs a second. life: seconds. size: radius as it starts and as it ends. spread: how far
## round the source it starts. push: how hard it billows out at first. from, to: its colour, new and
## old. alpha: how thick. hold: the share of its life before it starts to thin out.
const KINDS := {
	"screen": {"rate": 3.0, "life": 14.0, "size": [18.0, 58.0], "spread": 10.0, "push": 24.0,
			"from": Color(0.5, 0.5, 0.5), "to": Color(0.42, 0.42, 0.43), "alpha": 0.62, "hold": 0.3},
	"wreck": {"rate": 3.4, "life": 15.0, "size": [8.0, 44.0], "spread": 5.0, "push": 4.0,
			"from": Color(0.05, 0.045, 0.04), "to": Color(0.33, 0.32, 0.31), "alpha": 0.8, "hold": 0.25},
	"fire": {"rate": 3.0, "life": 9.0, "size": [6.0, 32.0], "spread": 6.0, "push": 4.0,
			"from": Color(0.07, 0.06, 0.055), "to": Color(0.32, 0.31, 0.3), "alpha": 0.65, "hold": 0.12},
	"hit": {"rate": 2.2, "life": 6.0, "size": [7.0, 26.0], "spread": 6.0, "push": 4.0,
			"from": Color(0.13, 0.125, 0.12), "to": Color(0.33, 0.32, 0.31), "alpha": 0.5, "hold": 0.1},
	"chimney": {"rate": 1.6, "life": 6.0, "size": [4.0, 18.0], "spread": 1.5, "push": 2.0,
			"from": Color(0.2, 0.195, 0.19), "to": Color(0.28, 0.275, 0.27), "alpha": 0.32, "hold": 0.1},
	"dust": {"rate": 0.0, "life": 2.6, "size": [9.0, 28.0], "spread": 8.0, "push": 42.0,
			"from": Color(0.34, 0.31, 0.27), "to": Color(0.3, 0.28, 0.25), "alpha": 0.42, "hold": 0.0},
}
const MAX_HITS := 18  # smoking shell holes at once: past that, the oldest goes out


class Puff:
	var pos: Vector2
	var vel: Vector2
	var age := 0.0
	var life := 1.0
	var r0 := 1.0
	var r1 := 1.0
	var turn := 0.0
	var spin := 0.0
	var alpha := 1.0
	var pic := 0
	var shade := 1.0
	var kind: Dictionary
	var glow := Color(0, 0, 0)


var main: Node
var wind := Vector2(WIND_SPEED, 0)  # the same everywhere, for the whole battle
var now := 0.0
var sources: Array = []  # {pos, kind, t: seconds left (INF: for good), dur, size, acc}
var puffs: Array[Puff] = []
var turn_n := 0
var phone := false


## Each battlefield has its own wind (--wind=degrees picks one, 0 blowing to the right, 90 down).
func setup(m: Node, seed_value: int) -> void:
	main = m
	z_index = 5
	phone = Settings.is_phone()
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([seed_value, "wind"])
	var ang := rng.randf() * TAU
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--wind="):
			ang = deg_to_rad(float(a.trim_prefix("--wind=")))
	wind = Vector2.from_angle(ang) * WIND_SPEED
	var mat := CanvasItemMaterial.new()
	mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	material = mat
	if "--hide-particles" in OS.get_cmdline_user_args():
		visible = false  # test aid


## Something that smokes for dur seconds, dwindling towards the end. Keep what it returns to stop it.
func add(kind: String, pos: Vector2, dur := INF, size := 1.0) -> Dictionary:
	var s := {"pos": pos, "kind": kind, "t": dur, "dur": dur, "size": size, "acc": 0.0}
	if not main.map_view.enabled:
		return s
	sources.append(s)
	if kind == "hit":
		var hits := sources.filter(func(o): return o.kind == "hit")
		if hits.size() > MAX_HITS:
			sources.erase(hits[0])
	return s


func stop(s: Dictionary) -> void:
	s.t = 0.0


## n puffs at once.
func burst(kind: String, pos: Vector2, n: int, size := 1.0) -> void:
	if not main.map_view.enabled:
		return
	for i in n:
		_puff(KINDS[kind], pos, size, 1.0)


## Lets the fires and chimneys that are there from the start get going before anyone looks.
func warm_up() -> void:
	for i in 70:
		_step(0.1)


func _puff(k: Dictionary, pos: Vector2, size: float, strength: float) -> void:
	var p := Puff.new()
	p.kind = k
	var out := Vector2.from_angle(randf() * TAU)
	p.pos = pos + out * sqrt(randf()) * float(k.spread) * size
	p.vel = out * randf_range(0.3, 1.0) * float(k.push)
	p.life = float(k.life) * randf_range(0.8, 1.15)
	p.r0 = float(k.size[0]) * size * randf_range(0.8, 1.2)
	p.r1 = float(k.size[1]) * size * randf_range(0.8, 1.2)
	p.turn = randf() * TAU
	p.spin = randf_range(-0.25, 0.25)
	p.alpha = float(k.alpha) * strength
	p.pic = randi() % 4
	p.shade = randf_range(0.82, 1.12)
	puffs.append(p)


func _process(dt: float) -> void:
	if not main.paused:
		_step(dt)
	queue_redraw()  # (paused too: the view can still move)


func _step(dt: float) -> void:
	now += dt
	var i := 0
	while i < sources.size():
		var s: Dictionary = sources[i]
		s.t -= dt
		if s.t <= 0.0:
			sources.remove_at(i)
			continue
		i += 1
		var k: Dictionary = KINDS[s.kind]
		# burns down over the last half of its time (a smoke grenade just runs out)
		var left: float = 1.0 if s.dur == INF or s.kind == "screen" else minf(1.0, 2.0 * s.t / s.dur)
		s.acc += dt * float(k.rate) * (0.7 if phone else 1.0) * (0.4 + 0.6 * left)
		while s.acc >= 1.0:
			s.acc -= 1.0
			_puff(k, s.pos, float(s.size) * (0.6 + 0.4 * left), 0.35 + 0.65 * left)
	var gust := wind * (1.0 + 0.2 * sin(now * 0.45) + 0.1 * sin(now * 1.13))
	var side := wind.orthogonal() * 0.35
	var grip := minf(1.0, dt * 1.4)
	var lights := _lights()
	turn_n = (turn_n + 1) % 4
	i = 0
	while i < puffs.size():
		var p := puffs[i]
		p.age += dt
		if p.age >= p.life:
			puffs[i] = puffs[-1]  # (which one is drawn over which doesn't matter)
			puffs.pop_back()
			continue
		# its own push dies away and the wind takes it, in slow eddies
		p.vel = p.vel.lerp(gust + side * sin(now * 0.7 + p.pos.x * 0.021 + p.pos.y * 0.017), grip)
		p.pos += p.vel * dt
		p.turn += p.spin * dt
		if i % 4 == turn_n:  # a quarter of them a frame is plenty
			p.glow = _glow_at(p.pos, lights)
		i += 1


## The lights bright enough to colour smoke: [position, reach, colour x strength].
func _lights() -> Array:
	var out: Array = []
	if main.light_fx == null:
		return out
	var all: Array = main.fire_lights.map(func(f): return f[0])
	for e in main.burning.values():
		if e.light != null:
			all.append(e.light)
	for a in main.light_fx.active:
		if a.e0 >= 1.8:
			all.append(a.light)
	for l in all:
		if l.enabled:
			out.append([l.position, l.texture_scale * 128.0, l.color * l.energy])
	return out


## The colour the lights near p give smoke there. However many and strong they are, it never gets
## past a warm tinge.
func _glow_at(p: Vector2, lights: Array) -> Color:
	var sum := Color(0, 0, 0)
	for l in lights:
		var reach: float = l[1]
		var d2: float = p.distance_squared_to(l[0])
		if d2 < reach * reach:
			var f := 1.0 - sqrt(d2) / reach
			sum += l[2] * (f * f)
	return sum * (1.0 / (1.0 + maxf(sum.r, maxf(sum.g, sum.b))))


func _draw() -> void:
	var view := get_canvas_transform().affine_inverse() * get_viewport_rect()
	for p in puffs:
		var k := p.age / p.life
		var r := lerpf(p.r0, p.r1, sqrt(k))
		if not view.intersects(Rect2(p.pos - Vector2(r, r), Vector2(r, r) * 2.0)):
			continue
		var hold: float = p.kind.hold
		var a := p.alpha * minf(1.0, p.age * 2.5)
		if k > hold:
			a *= pow(1.0 - (k - hold) / (1.0 - hold), 1.4)
		var col: Color = p.kind.from.lerp(p.kind.to, k) * p.shade
		var take := 0.07 + col.r * 0.35  # pale smoke catches more light than black
		col = Color(col.r + p.glow.r * take, col.g + p.glow.g * take, col.b + p.glow.b * take, a)
		draw_set_transform(p.pos, p.turn, Vector2(r, r))
		draw_texture_rect_region(TEX, Rect2(-1, -1, 2, 2), Rect2(p.pic * CELL, 0, CELL, CELL), col)
