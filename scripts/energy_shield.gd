class_name EnergyShield
extends Node2D
## A forcefield round a giant ("shield" in GameData.VEHICLES). It takes every hit from outside it until it's worn
## down. Left alone for a while it slowly recovers; worn down to nothing it collapses, and that's the end
## of it: the generator has burnt out. Anyone close enough to be inside it isn't stopped by it.

const LIGHT_HIT := 0.12  # what small arms and stray flames take off it
const FADE := 0.5
const BLOW := 1.2       # how long a blow shows (as in the shader)

static var _shader: Shader

var points := 30.0
var most := 30.0
var recover := 0.4
var after := 10.0      # seconds without a hit before it recovers
var half := Vector2(100, 70)
var colour := Color(0.25, 0.6, 1.0)
var down := false      # it has collapsed
var quiet := 0.0
var level := 1.0       # for drawing: fades out as it goes
var _buzzed := 1.0     # seconds since its last buzz (a burst of rifle fire makes one, not thirty)
var _blows: Array = []  # [point (its own frame), age, how hard]


static func make(owner_: Node2D, def: Dictionary, length: float, width: float) -> EnergyShield:
	var s := EnergyShield.new()
	s.points = def.points
	s.most = def.points
	s.recover = def.recover
	s.after = def.after
	s.colour = def.colour
	s.half = Vector2(length, width) * 0.5 + Vector2.ONE * float(def.margin)
	if _shader == null:
		_shader = load("res://scripts/energy_shield.gdshader")
	var m := ShaderMaterial.new()
	m.shader = _shader
	m.set_shader_parameter("half_size", s.half)
	m.set_shader_parameter("tint", s.colour)
	s.material = m
	owner_.add_child(s)
	return s


func up() -> bool:
	return not down


## Is this point (in its own frame) inside it?
func holds(p: Vector2) -> bool:
	var q := p.abs() / half
	return pow(q.x, 3.2) + pow(q.y, 3.2) < 1.0


## Where a shot from outside (its own frame) meets it.
func rim(from: Vector2) -> Vector2:
	var q := from.abs() / half
	return from / maxf(pow(pow(q.x, 3.2) + pow(q.y, 3.2), 1.0 / 3.2), 0.01)


## Takes a hit from this way. Returns true if that brought it down.
func take(w: Dictionary, from: Vector2) -> bool:
	var dmg := float(w.get("vdmg", w.dmg)) if int(w.get("pen", 0)) >= 5 else LIGHT_HIT
	quiet = 0.0
	points -= dmg
	_blows.append([rim(from), 0.0, clampf(0.35 + dmg * 0.12, 0.35, 1.2)])
	if _blows.size() > 6:
		_blows.pop_front()
	if points <= 0.0:
		points = 0.0
		down = true
	return down


## Time for another buzz?
func buzz() -> bool:
	if _buzzed < 0.18:
		return false
	_buzzed = 0.0
	return true


func tick(dt: float) -> void:
	_buzzed += dt
	if down:
		level = move_toward(level, 0.0, dt / FADE)
	else:
		quiet += dt
		if quiet > after:
			points = minf(most, points + recover * dt)
	for b in _blows:
		b[1] += dt
	_blows = _blows.filter(func(b): return b[1] < BLOW)
	visible = level > 0.0


## Lays it over its owner, turned the way it faces.
func place(pos: Vector2, angle: float) -> void:
	position = pos
	rotation = angle
	if not visible:
		return
	var v := PackedVector4Array()
	for i in 6:
		if i < _blows.size():
			var b: Array = _blows[i]
			v.append(Vector4(b[0].x, b[0].y, b[1], b[2]))
		else:
			v.append(Vector4(0, 0, 99, 0))
	material.set_shader_parameter("blows", v)
	material.set_shader_parameter("left", points / most)
	material.set_shader_parameter("level", level)


func _draw() -> void:
	draw_rect(Rect2(-half, half * 2.0), Color.WHITE)
