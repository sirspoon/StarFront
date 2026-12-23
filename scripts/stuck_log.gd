class_name StuckLog
extends RefCounted
## Test aid (--log-stuck, with --autotest): finds units that have stopped with nothing to show for it.
## A squad or vehicle counts as idle once it has stood still and not fired for IDLE seconds, away from
## the objective and with nobody pinned or fighting hand to hand; a single unit counts as held if it has
## somewhere to go and hasn't got anywhere for HELD seconds. Each is printed (STUCK lines) with what it
## knew at the time, and the battle ends with a STUCKSUM line of totals per kind and side.

const IDLE := 30.0
const HELD := 12.0

var main: Node
var check := 0.0
var still := {}   # squad or vehicle -> {pos, t, told}
var held := {}    # soldier -> {pos, t, told}
var total := {}   # "idle foot" ... -> [seconds side 0, seconds side 1]
var field := [0.0, 0.0]  # unit-seconds on the field, to compare with


func _init(m: Node) -> void:
	main = m


func tick(dt: float) -> void:
	check -= dt
	if check > 0.0:
		return
	check = 1.0
	for sq in main.squads:
		if sq.vehicle() != null:
			for v in sq.vehicles():
				if v.is_alive():
					_unit(v, sq, [v], v.position, "tank" if v.role == "tank" else v.role)
		elif not sq.effective().is_empty():
			_unit(sq, sq, sq.effective(), sq.center(), "mortar" if sq.has_mortars() else "foot")
	for s in main.soldiers:
		_man(s)


func _unit(key, sq: Squad, men: Array, at: Vector2, kind: String) -> void:
	field[sq.team] += 1.0
	var e: Dictionary = still.get_or_add(key, {"pos": at, "t": main.time, "told": false})
	var busy: bool = main.map.objective_rect.grow(60.0).has_point(at) or men.any(func(m): return main.time - m.last_fire_time < 2.0 \
			or m.in_melee or m.charging != null or m.state != Soldier.State.READY)
	if busy or at.distance_to(e.pos) > 20.0:
		still[key] = {"pos": at, "t": main.time, "told": false}
		return
	var idle: float = main.time - e.t
	if idle < IDLE:
		return
	_add("idle " + kind, sq.team, 1.0 if e.told else IDLE)
	if e.told:
		return
	e.told = true
	var foe: Soldier = main.nearest_seen_enemy(sq.team, at)
	var can := men.any(func(m): return m.pick_target(m.weapon if not m.is_vehicle else m.slots[0].weapon, m.position) != null)
	print("STUCK %.0f s %s %s (%s) at %s: %s, enemy %s, %s, objective %d away" % [main.time, sq.faction, sq.name, kind, at.round(),
			"has a path" if men.any(func(m): return m.path_i < m.path.size()) else "no path",
			"none" if foe == null else "%s %d away" % [foe.kind, int(foe.position.distance_to(at))],
			"has a shot" if can else "no shot", int(main.map.objective_rect.get_center().distance_to(at))])


func _man(s: Soldier) -> void:
	if not s.is_alive() or s.state == Soldier.State.EMBARKED or s.path_i >= s.path.size() or s.in_melee or s.mortar_set > 0.0 \
			or (s.state == Soldier.State.PINNED):
		held.erase(s)
		return
	var e: Dictionary = held.get_or_add(s, {"pos": s.position, "t": main.time, "told": false})
	if s.position.distance_to(e.pos) > 8.0:
		held[s] = {"pos": s.position, "t": main.time, "told": false}
		return
	if main.time - e.t < HELD:
		return
	_add("held " + ("vehicle" if s.is_vehicle else "man"), s.team, 1.0 if e.told else HELD)
	if not e.told:
		e.told = true
		print("HELD %.0f s %s %s of %s at %s: %s, next point %s, path left %d, on %s" % [main.time, s.faction, s.kind, s.squad.name, s.position.round(),
				"waiting for squad" if s.wait_for_squad else "moving", s.path[s.path_i].round(), s.path.size() - s.path_i,
				main.map.terrain_name(s.position)])


func _add(what: String, team: int, secs: float) -> void:
	total.get_or_add(what, [0.0, 0.0])[team] += secs


func report() -> void:
	print("STUCKSUM " + JSON.stringify({"field": field, "secs": total}))
