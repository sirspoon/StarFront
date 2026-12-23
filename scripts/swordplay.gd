class_name Swordplay
extends RefCounted
## How a man with a blade carries and swings it: the cuts, chops and thrusts of close combat (wound
## up before each blow falls), parries, the sway of it as he walks, and a flourish now and then when
## he isn't fighting. For looks only: nothing here changes how a fight goes, and it has its own random numbers.
## Soldier draws the arm and blade at `pose`; lying men keep theirs still (Soldier._draw_blade).
##
## A pose is [hand x, hand y, blade angle, blade length, body twist]: the hand in radii in his own
## frame (facing +x, his left is -y), the length foreshortened as the point tips up towards the sky:
## 0 straight up, below 0 tipped over to point the other way.

const REST := [0.25, -0.75, -0.75, 1.0, 0.0]      # low by his side
const RUN := [0.2, -1.0, -1.25, 1.0, 0.0]         # out to the side as he runs
const CHARGE := [0.15, -1.1, -1.9, 0.85, -0.15]   # drawn back to strike
const GUARD := [0.8, -0.55, -0.25, 1.0, 0.0]
const KNIFE_GUARD := [0.8, -0.6, -0.15, 1.0, 0.0]

const WIND := 0.3    # seconds before a blow falls that he starts to wind up
const TRAIL := 0.1   # seconds of the blade's path shown behind it

## Blows: [the wind-up's pose, then the cut's poses each with its time in seconds]. The blow lands
## as the cut starts.
const BLOWS := {
	"forehand": [[0.0, -1.2, -2.4, 0.9, -0.35],
		[0.06, 0.8, -1.0, -1.1, 1.0, 0.0], [0.12, 1.15, -0.25, 0.1, 1.0, 0.25], [0.2, 0.95, 0.3, 1.3, 1.0, 0.45], [0.34, 0.75, 0.4, 1.7, 0.95, 0.4]],
	"backhand": [[0.75, 0.4, 1.9, 0.9, 0.45],
		[0.06, 1.05, 0.15, 1.0, 1.0, 0.2], [0.12, 1.15, -0.45, -0.1, 1.0, -0.1], [0.2, 0.75, -1.0, -1.4, 1.0, -0.35], [0.34, 0.35, -1.15, -2.0, 0.9, -0.35]],
	"overhead": [[0.2, -0.55, -0.15, -0.75, -0.15],
		[0.06, 0.65, -0.5, -0.1, 0.15, 0.0], [0.13, 1.2, -0.3, 0.0, 1.05, 0.15], [0.32, 1.1, -0.3, 0.1, 0.95, 0.1]],
	"thrust": [[-0.1, -0.95, -0.1, 1.0, -0.3],
		[0.08, 1.4, -0.3, 0.05, 1.0, 0.25], [0.16, 1.35, -0.3, 0.05, 1.0, 0.25], [0.34, 0.8, -0.55, -0.2, 1.0, 0.0]],
	"whirl": [[0.2, -1.2, -1.9, 1.0, -0.5],
		[0.1, 0.9, -0.95, -0.8, 1.0, 0.7], [0.2, 0.9, -0.95, -0.7, 1.0, 2.6], [0.3, 0.9, -0.95, -0.7, 1.0, 4.6], [0.42, 0.85, -0.7, -0.4, 1.0, TAU]],
}
const PARRY := [[0.07, 1.0, -0.15, -1.2, 1.0, 0.15], [0.16, 1.05, -0.1, -1.3, 1.0, 0.15], [0.3, 0.8, -0.5, -0.4, 1.0, 0.0]]

## Flourishes: poses with their times, ending near how he carries it.
const FLOURISHES := {
	# twirled forwards beside him, twice
	"twirl": [[0.18, 0.4, -1.1, -0.35, 1.0, 0.0], [0.3, 0.45, -1.15, -0.2, 0.0, 0.0], [0.42, 0.4, -1.15, -0.1, -0.95, -0.05],
		[0.54, 0.35, -1.1, -0.2, 0.0, 0.0], [0.66, 0.4, -1.1, -0.35, 1.0, 0.05], [0.77, 0.45, -1.15, -0.2, 0.0, 0.0],
		[0.88, 0.4, -1.15, -0.1, -0.95, -0.05], [0.99, 0.35, -1.1, -0.25, 0.0, 0.0], [1.12, 0.35, -1.0, -0.5, 1.0, 0.0], [1.35, 0.25, -0.8, -0.75, 1.0, 0.0]],
	# swept in a full circle over his head
	"circle": [[0.2, 0.4, -1.1, -1.5, 1.0, -0.2], [0.36, 0.2, -0.9, -3.0, 0.9, -0.1], [0.5, 0.3, -0.6, -4.5, 0.9, 0.1],
		[0.64, 0.7, -0.6, -6.0, 1.0, 0.15], [0.8, 0.6, -1.0, -7.4, 1.0, 0.0], [1.05, 0.25, -0.8, -7.03, 1.0, 0.0]],
	# two easy cuts across him, there and back
	"figure eight": [[0.25, 0.1, -1.2, -2.2, 0.9, -0.25], [0.4, 0.9, -0.85, -0.9, 1.0, 0.0], [0.55, 1.05, -0.1, 0.6, 1.0, 0.2],
		[0.72, 0.75, 0.3, 1.7, 0.7, 0.3], [0.88, 0.7, 0.0, 1.5, 0.1, 0.2], [1.02, 1.0, -0.2, 0.8, 0.9, 0.05], [1.17, 1.05, -0.65, -0.5, 1.0, -0.1],
		[1.34, 0.5, -1.15, -1.8, 1.0, -0.2], [1.6, 0.25, -0.8, -0.75, 1.0, 0.0]],
	# raised upright before him, then swept down to his side
	"salute": [[0.3, 0.75, -0.35, -0.3, 0.2, 0.0], [0.75, 0.75, -0.35, -0.3, 0.15, 0.0], [0.95, 0.9, -0.8, -0.8, 0.9, 0.0],
		[1.12, 0.5, -1.15, -1.7, 1.0, -0.1], [1.45, 0.25, -0.8, -0.75, 1.0, 0.0]],
}

var man: Soldier
var pose: Array = REST.duplicate()
var great := false    # a big blade, swung wide (not a knife)
var move: Array = []  # what he's doing with it: poses with their times, from where it was
var move_t := 0.0
var fighting := false # the move is a blow or a parry, not a flourish
var blow := ""        # the blow he's winding up for, or the last he struck
var wound := false
var until_flourish := 3.0
var rng := RandomNumberGenerator.new()


## For a man who fights with a blade (null for anyone else).
static func make(s: Soldier) -> Swordplay:
	if not s.kind in ["oathblade", "blade_champion", "raider", "raider_sgt"]:
		return null
	var p := Swordplay.new()
	p.man = s
	p.great = s.kind != "raider"
	p.rng.seed = s.get_instance_id()
	p.until_flourish = p.rng.randf_range(1.0, 6.0)
	return p


## Always has it out (the raiders sheathe theirs).
func carried() -> bool:
	return man.faction == "sworn"


func drawn() -> bool:
	return carried() or man.in_melee or man.charging != null or not move.is_empty()


func tick(dt: float, now: float) -> void:
	if man.posture == "prone" or not man._in_view():
		_drop()
		return
	if not man.in_melee and fighting and wound:
		_drop()  # the fight ended before the blow fell
	if man.in_melee and not fighting:
		move = []  # no more showing off
	if man.in_melee and not wound and man.melee_cd <= WIND and move.is_empty():
		_wind_up()
	elif not man.in_melee and man.charging == null and carried():
		until_flourish -= dt
		if until_flourish <= 0.0 and move.is_empty():
			_maybe_flourish(now)
	if not move.is_empty():
		move_t += dt
		if move_t < float(move[-1][0]):
			pose = pose_at(move_t)
			return
		pose = move[-1].slice(1)
		if wound:
			return  # held there until the blow falls
		pose[2] = wrapf(pose[2], -PI, PI)
		pose[4] = wrapf(pose[4], -PI, PI)
		move = []
		fighting = false
	# back to how he carries it, which sways as he goes
	var to := _carry()
	var k := 1.0 - exp(-dt * 9.0)
	for i in 5:
		pose[i] = lerpf(pose[i], to[i], k)


## How he's holding it when he isn't doing anything with it.
func _carry() -> Array:
	var p: Array = REST
	if man.in_melee:
		p = GUARD if great else KNIFE_GUARD
	elif man.charging != null:
		p = CHARGE if great else KNIFE_GUARD
	elif man.moving and man.running:
		p = RUN
	p = p.duplicate()
	if man.moving:
		var s := sin(man.walk)  # with his stride
		p[0] += 0.18 * s
		p[1] -= 0.06 * absf(s)
		p[2] += 0.2 * s
		p[4] += 0.05 * s
	return p


func _drop() -> void:
	move = []
	wound = false
	fighting = false
	pose = REST.duplicate()


func _start(keys: Array, fight: bool) -> void:
	move = [[0.0] + pose]
	move.append_array(keys)
	move_t = 0.0
	fighting = fight


func _pick_blow() -> void:
	var roll := rng.randf()
	if not great:
		blow = "thrust" if roll < 0.5 else ("backhand" if blow == "forehand" else "forehand")
	elif carried() and roll < (0.2 if man.kind == "blade_champion" else 0.1) and blow != "whirl":
		blow = "whirl"
	elif roll < 0.4 and blow != "overhead":
		blow = "overhead"
	elif roll > 0.92:
		blow = "thrust"
	else:
		blow = "backhand" if blow == "forehand" else "forehand"  # there and back again


func _wind_up() -> void:
	_pick_blow()
	_start([[clampf(man.melee_cd, 0.05, WIND)] + BLOWS[blow][0]], true)
	wound = true


## The blow falls now (Soldier._strike).
func strike() -> void:
	if man.posture == "prone" or not man._in_view():
		return
	if not wound:
		_pick_blow()
		pose = BLOWS[blow][0].duplicate()
	wound = false
	_start(BLOWS[blow].slice(1), true)


## He fends a blow off, unless he's in the middle of his own.
func parry() -> void:
	if man.in_melee and man.posture != "prone" and move.is_empty() and man._in_view():
		_start(PARRY, true)


func _maybe_flourish(now: float) -> void:
	until_flourish = rng.randf_range(2.5, 6.0) if man.moving else rng.randf_range(4.0, 10.0)
	if man.state != Soldier.State.READY or man.burst_left > 0 or man.flash > 0.0:
		return
	if not man.moving and man._squad_engaged(now):
		return  # busy shooting
	flourish(["twirl", "circle", "figure eight"][rng.randi() % 3] if man.moving else FLOURISHES.keys()[rng.randi() % FLOURISHES.size()])


func flourish(which: String) -> void:
	_start(FLOURISHES[which], false)


## Where the current move has him at time t, flowing smoothly through its poses.
func pose_at(t: float) -> Array:
	var i := 0
	while i < move.size() - 2 and t >= float(move[i + 1][0]):
		i += 1
	var a: Array = move[i]
	var b: Array = move[i + 1]
	var before: Array = move[i - 1] if i > 0 else a
	var after: Array = move[i + 2] if i + 2 < move.size() else b
	var span: float = b[0] - a[0]
	var u := clampf((t - float(a[0])) / span, 0.0, 1.0)
	var out := []
	for j in range(1, 6):
		out.append(cubic_interpolate_in_time(a[j], b[j], before[j], after[j], u, span,
				float(before[0]) - float(a[0]) if i > 0 else -span, float(after[0]) - float(a[0]) if i + 2 < move.size() else span * 2.0))
	return out


## The last moments of the blade's path, newest first, for the blur behind it.
func trail() -> Array:
	var out := []
	if move.is_empty() or wound:
		return out
	for k in 11:
		var t := move_t - TRAIL * k / 10.0
		if t < 0.0:
			break
		out.append(pose_at(t))
	return out


## Changes when he needs redrawing.
func look() -> int:
	return hash([int(pose[0] * 14.0), int(pose[1] * 14.0), int(pose[2] * 24.0), int(pose[3] * 14.0), int(pose[4] * 24.0), move.is_empty()])
