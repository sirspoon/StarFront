class_name Wheels
extends RefCounted
## Driving for vehicles on wheels (GameData.VEHICLES "wheels": the tightest circle, in map units, that the
## back axle can follow). The front wheels steer and the back ones follow, so it only turns while it rolls.
## Along its path it steers at a point a little way ahead (_follow). When it can't get round to that
## in one sweep (the way is behind it, or a wall is in the way) it plans a manoeuvre: a wide turn, backing up,
## or a three-point turn, whichever is quickest and clear of walls (_plan). If there is none it shuffles
## round where it stands, slowly (_shuffle), so that it can't be trapped.

const BASE := 20.4        # between the axles (tools/sprites/vehicles.py: the wheels are at x = +-10.2)
const STEER_RATE := 2.8   # how fast the front wheels swing over, radians a second
const LOOK := 40.0        # how far ahead along the path it steers for
const ARRIVED := 6.0
const NEAR_ENOUGH := 16.0 # this close and off to one side or behind: not worth a manoeuvre
const BACK_COST := 1.4    # what a unit of reversing costs against one forwards, and each change of gear
const GEAR_COST := 22.0
const CROWD_COST := 20.0  # each piece of a manoeuvre that runs up against another vehicle
const STEP := 12.0        # each piece of a planned manoeuvre
const GRAZE := 4.0        # how far past the usual clearance from walls it may stray
const HEADINGS := 16
const MAX_STATES := 700   # it gives up looking after this many

var v: Vehicle
var radius := 32.0
var steer := 0.0          # the front wheels' angle, right positive
var moves: Array = []     # the manoeuvre under way: [gear (1 / -1), curvature, distance left]
var lined_up_with := 0    # the point of the path the manoeuvre ends up facing
var tries := 0            # manoeuvres since it last got further along the path
var best_i := 0
var think := 0.0          # until it may plan again after finding nothing
var shuffle := 0.0        # seconds of shuffling left
var stalls := 0
var blocked := false      # it has just come up against a wall: following the path won't do
var plans := 0            # (for --test-wheels)
var shuffles := 0


func _init(vehicle: Vehicle, r: float) -> void:
	v = vehicle
	radius = r


func max_steer() -> float:
	return atan(BASE / radius)


## A new order.
func reset() -> void:
	moves.clear()
	think = 0.0
	shuffle = 0.0
	stalls = 0
	blocked = false
	tries = 0
	best_i = 0


## One frame of driving along v.path. Returns how far it rolled (backwards is negative).
func drive(dt: float) -> float:
	think -= dt
	_next_point()
	var target := v.path[v.path_i]
	var final := v.path_i == v.path.size() - 1
	var dist := v.position.distance_to(target)
	var ahead := absf(wrapf((target - v.position).angle() - v.facing, -PI, PI))
	if v.reversing:
		ahead = PI - ahead
	if final and (dist < ARRIVED or (dist < NEAR_ENOUGH and ahead > 1.1)):
		v.path_i += 1
		moves.clear()
		return 0.0
	_watch_progress(dt, dist)
	if v.path_i >= v.path.size():
		return 0.0
	var heading := Vector2.from_angle(v.facing) * (-1.0 if v.reversing else 1.0)
	var top := v.speed * (1.35 if v.running else 1.0) * sqrt(v.map.speed_mult(v.position) * v.map.slope_mult(v.position, heading))
	v.moving = true
	if shuffle > 0.0:
		return _shuffle(dt, target, top)
	if moves.is_empty() and (blocked or not _can_follow(target)):
		blocked = false
		if think <= 0.0:
			tries += 1
			moves = _plan() if tries < 6 else []  # (shunting to and fro and getting nowhere?)
			plans += 1
		if moves.is_empty():
			think = 1.0
			shuffle = 1.0
			shuffles += 1
			tries = 0
			return 0.0
	if moves.is_empty():
		return _follow(dt, target, final, dist, top)
	return _manoeuvre(dt, top)


## Steer for the furthest point of the path within reach that it can see its way to.
func _next_point() -> void:
	while v.path_i + 1 < v.path.size() and v.position.distance_to(v.path[v.path_i + 1]) < LOOK \
			and _clear_line(v.position, v.path[v.path_i + 1]):
		v.path_i += 1
	if v.path_i > best_i:
		best_i = v.path_i
		tries = 0


## Held up (by another vehicle, say): near enough will do, or think again.
func _watch_progress(dt: float, dist: float) -> void:
	v.drive_t += dt
	if v.position.distance_to(v.drive_from) > 6.0:
		v.drive_t = 0.0
		v.drive_from = v.position
		stalls = 0
	elif v.drive_t > 1.8:
		v.drive_t = 0.0
		stalls += 1
		moves.clear()
		if dist < v.length:
			v.path_i += 1
		elif stalls >= 2:
			shuffle = 1.0
			shuffles += 1


func _follow(dt: float, target: Vector2, final: bool, dist: float, top: float) -> float:
	v.reversing = false
	var want := clampf(atan(_curve_to(v.position, v.facing, target) * BASE), -max_steer(), max_steer())
	steer = move_toward(steer, want, STEER_RATE * dt)
	var goal := top * (1.0 - 0.5 * absf(want) / max_steer())
	if final:
		goal = minf(goal, maxf(8.0, sqrt(2.0 * top * 1.2 * dist)))  # brake to stop on the spot
	return _roll(dt, goal, top, dist)


func _manoeuvre(dt: float, top: float) -> float:
	var m: Array = moves[0]
	var back: bool = m[0] < 0
	if back != v.reversing and v.cur_speed > 1.0:
		v.cur_speed = move_toward(v.cur_speed, 0.0, top * 1.8 * dt)  # stop before changing gear
		return _step(v.cur_speed * dt)
	v.reversing = back
	var want := atan(float(m[1]) * BASE)
	steer = move_toward(steer, want, STEER_RATE * dt)
	var goal := top * (0.45 if back else 0.6)
	if absf(steer - want) > 0.3:
		goal = 0.0 if v.cur_speed < 1.0 else minf(goal, top * 0.15)  # still winding the wheel round
	if moves.size() > 1 and moves[1][0] != m[0]:
		goal = minf(goal, maxf(8.0, sqrt(2.0 * top * 1.2 * float(m[2]))))
	var rolled := _roll(dt, goal, top, m[2])
	m[2] -= absf(rolled)
	if m[2] < 0.5 and not moves.is_empty():
		moves.pop_front()
		if moves.is_empty():
			v.path_i = maxi(v.path_i, mini(lined_up_with, v.path.size() - 1))
	return rolled


func _roll(dt: float, goal: float, top: float, most: float) -> float:
	v.cur_speed = move_toward(v.cur_speed, goal, top * (0.6 if goal > v.cur_speed else 1.4) * dt)
	return _step(minf(v.cur_speed * dt, most))


## Rolls that far the way it's in gear, the back axle straight along the hull and the nose swinging round.
func _step(d: float) -> float:
	var ds := -d if v.reversing else d
	var rear := v.position - Vector2.from_angle(v.facing) * BASE * 0.5
	var turn := ds * tan(steer) / BASE
	rear += Vector2.from_angle(v.facing + turn * 0.5) * ds
	var to := rear + Vector2.from_angle(v.facing + turn) * BASE * 0.5
	if not _near_open(to) and _near_open(v.position):
		v.cur_speed = 0.0  # a wall: stop, and think again
		moves.clear()
		blocked = true
		return 0.0
	v.facing = wrapf(v.facing + turn, -PI, PI)
	v.position = to
	return ds


## The last resort, in a spot too tight to turn in: small shunts, turning a little at each.
func _shuffle(dt: float, target: Vector2, top: float) -> float:
	shuffle -= dt
	moves.clear()
	v.reversing = false
	var diff := wrapf((target - v.position).angle() - v.facing, -PI, PI)
	steer = move_toward(steer, clampf(diff, -max_steer(), max_steer()), STEER_RATE * dt)
	v.facing = wrapf(v.facing + clampf(diff, -1.0, 1.0) * dt, -PI, PI)
	v.cur_speed = top * 0.25 * maxf(0.0, cos(diff))
	var d := minf(v.cur_speed * dt, v.position.distance_to(target))
	v.position += Vector2.from_angle(v.facing) * d
	return d


# ---------------------------------------------------------------- can it get there?

func _open(p: Vector2) -> bool:
	return v.map.vehicle_can_be_at(v.map.cell_of(p))


## The same, give or take GRAZE: plans keep strictly clear of walls, but it needn't stop dead over a hair's breadth.
func _near_open(p: Vector2) -> bool:
	return _open(p) or _open(p + Vector2(GRAZE, 0)) or _open(p - Vector2(GRAZE, 0)) or _open(p + Vector2(0, GRAZE)) or _open(p - Vector2(0, GRAZE))


func _clear_line(a: Vector2, b: Vector2) -> bool:
	var n := ceili(a.distance_to(b) / 8.0)
	for i in range(1, n + 1):
		if not _open(a.lerp(b, float(i) / n)):
			return false
	return true


## The curve (1 / radius, right positive) that takes it from there, facing that way, onto the target.
func _curve_to(pos: Vector2, facing: float, target: Vector2) -> float:
	var to := target - (pos - Vector2.from_angle(facing) * BASE * 0.5)
	return 2.0 * sin(to.angle() - facing) / maxf(to.length(), 1.0)


## Will simply steering for the target do, without having to turn too sharply or hitting a wall?
func _can_follow(target: Vector2) -> bool:
	if absf(wrapf((target - v.position).angle() - v.facing, -PI, PI)) > 1.2:
		return false
	var curve := _curve_to(v.position, v.facing, target)
	if absf(curve) * radius > 1.35:
		return false
	return not _open(v.position) or _sweep_clear(v.position, v.facing, clampf(curve, -1.0 / radius, 1.0 / radius),
			v.position.distance_to(target))


func _sweep_clear(pos: Vector2, facing: float, curve: float, far: float) -> bool:
	var rear := pos - Vector2.from_angle(facing) * BASE * 0.5
	var n := ceili(far / 8.0)
	var ds := far / maxi(n, 1)
	for i in n:
		rear += Vector2.from_angle(facing + curve * ds * 0.5) * ds
		facing += curve * ds
		if not _open(rear + Vector2.from_angle(facing) * BASE * 0.5):
			return false
	return true


## Looks for the cheapest way to get lined up with the path: pieces of driving forwards or back, straight or
## at full lock, tried nearest first (A* over where it is and which way it faces).
func _plan() -> Array:
	var spots := PackedVector2Array()  # the stretch of path to get on to
	var far := 0.0
	var at := v.position
	for i in range(v.path_i, v.path.size()):
		far += at.distance_to(v.path[i])
		at = v.path[i]
		spots.append(at)
		if far > 100.0:
			break
	var ends := v.path_i + spots.size() == v.path.size()
	var states: Array = [[v.position, v.facing, 0.0, -1, 0, 0.0]]  # position, facing, cost, came from, gear, curvature
	var best := {}
	var queue := {0: [0]}  # guessed total cost / 4 -> states
	var tried := 0
	var others: Array = v.main.soldiers.filter(func(o): return o.is_vehicle and o != v and o.is_alive() \
			and o.position.distance_to(v.position) < 160.0)
	var tight := not _open(v.position)        # close in by a wall: let it out the way it got there
	var free := not _near_open(v.position)    # shoved right up against one: anything goes, to begin with
	while not queue.is_empty() and tried < MAX_STATES:
		var k: int = queue.keys().min()
		var i: int = queue[k].pop_back()
		if queue[k].is_empty():
			queue.erase(k)
		var s: Array = states[i]
		if s[2] > best.get(_key(s[0], s[1]), INF):
			continue
		tried += 1
		var with := _lined_up(s[0], s[1], spots, ends) if i > 0 else -1
		if with >= 0:
			lined_up_with = v.path_i + with
			return _moves_to(states, i)
		for gear in [1, -1]:
			for side in [0, -1, 1]:
				var curve: float = side / radius
				var ds: float = STEP * gear
				var f: float = s[1]
				var rear: Vector2 = s[0] - Vector2.from_angle(f) * BASE * 0.5
				var mid: Vector2 = rear + Vector2.from_angle(f + curve * ds * 0.25) * ds * 0.5
				if not tight and not _open(mid + Vector2.from_angle(f + curve * ds * 0.5) * BASE * 0.5):
					continue
				rear += Vector2.from_angle(f + curve * ds * 0.5) * ds
				f = wrapf(f + curve * ds, -PI, PI)
				var p := rear + Vector2.from_angle(f) * BASE * 0.5
				if not _open(p) and not (tight and p.distance_to(v.position) < 30.0 and (free or _near_open(p))):
					continue
				var cost: float = s[2] + STEP * (1.0 if gear > 0 else BACK_COST) + (GEAR_COST if s[4] == -gear else 0.0)
				if s[4] == gear and s[5] != curve:
					cost += 2.0  # rather one long turn than a wiggle
				for o in others:
					if p.distance_to(o.position) < v.radius + o.radius + 4.0:
						cost += CROWD_COST  # rather turn away from the vehicle alongside
				var key := _key(p, f)
				if cost >= best.get(key, INF):
					continue
				best[key] = cost
				states.append([p, f, cost, i, gear, curve])
				var b := int((cost + _guess(p, f, spots, ends)) / 4.0)
				if queue.has(b):
					queue[b].append(states.size() - 1)
				else:
					queue[b] = [states.size() - 1]
	return []


func _key(p: Vector2, f: float) -> int:
	return (int(p.x / 8.0) * 4096 + int(p.y / 8.0)) * HEADINGS + posmod(roundi(f / TAU * HEADINGS), HEADINGS)


## Roughly how much more driving it takes from there.
func _guess(p: Vector2, f: float, spots: PackedVector2Array, ends: bool) -> float:
	var goal := spots[spots.size() - 1]
	var d := p.distance_to(goal)
	var off := absf(wrapf((goal - p).angle() - f, -PI, PI)) if d > 1.0 else 0.0
	if ends and d < 100.0:
		off = minf(off, PI - off)  # it can back on to the last spot
	return maxf(0.0, d - LOOK) + off * radius * 0.8


## The spot of the path that it could simply steer for from there, or -1.
func _lined_up(p: Vector2, f: float, spots: PackedVector2Array, ends: bool) -> int:
	var last := spots.size() - 1
	if ends and p.distance_to(spots[last]) < STEP * 0.7:
		return last
	for j in range(last, -1, -1):
		var d := p.distance_to(spots[j])
		if d > LOOK or d < 8.0:
			continue
		var off := (spots[j] - p).angle()
		var curve := _curve_to(p, f, spots[j])
		if absf(wrapf(off - f, -PI, PI)) > 0.6 or absf(curve) * radius > 0.9:
			continue
		if j < last and absf(wrapf((spots[j + 1] - spots[j]).angle() - f, -PI, PI)) > 1.1:
			continue
		if _clear_line(p, spots[j]) and _sweep_clear(p, f, curve, d):
			return j
	return -1


func _moves_to(states: Array, i: int) -> Array:
	var out: Array = []
	while i > 0:
		var s: Array = states[i]
		if not out.is_empty() and out[0][0] == s[4] and out[0][1] == s[5]:
			out[0][2] += STEP
		else:
			out.push_front([s[4], s[5], STEP])
		i = s[3]
	return out
