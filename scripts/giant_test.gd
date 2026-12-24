class_name GiantTest
extends RefCounted
## Test aids for giants (see Giant), all with --autotest --goliath:
##   --test-goliath: nobody fights; checks boarding, firing ports, driving through the objective, getting
##     out and back in, the shield, each part breaking and what that stops, and its destruction.
##   --demo-goliath: the giant drives into the building nearest to it with nobody fighting, for filming or a picture.
##   --test-goliath-guns: men of the other side stand in the open round the Goliath, and then round a Vigil, for 15 s;
##     prints the hits and the wounds each vehicle did, by where they stood (nobody aboard, main guns silent).
##   --demo-shield: it stands still in the open at --shot-at while a tank shell and then a burst of rifle fire strike the shield,
##     every 3 s from the first second on.
##   --gallery-goliath: three side by side at --shot-at: whole and shielded, damaged, wrecked.


static func _giant(m: Node) -> Giant:
	for s in m.soldiers:
		if s.is_giant:
			return s
	return null


static func _say(what: String, ok: bool, more := "") -> void:
	print("goliath: %s %s%s" % ["ok  " if ok else "FAIL", what, "  (%s)" % more if more != "" else ""])


## Nobody fires or moves by themselves.
static func _quiet(m: Node) -> void:
	m.ais.clear()
	m.support.left = [0, 0]
	for sq in m.squads:
		sq.no_ai = true
	for s in m.soldiers:
		if s.team != m.player_team or not s.is_giant:
			s.cooldown = 99999.0
			s.melee_cd = 99999.0
			if s.is_vehicle:
				for sl in s.slots:
					sl.cooldown = 99999.0


static func _wait(m: Node, secs: float) -> void:
	var until: float = m.time + secs
	while m.time < until:
		await m.get_tree().physics_frame


static func run(m: Node) -> void:
	var g := _giant(m)
	_quiet(m)
	for sl in g.slots:
		sl.cooldown = 99999.0
	await _wait(m, 0.5)
	var map: BattleMap = m.map
	var aboard := g.passengers.size()
	_say("squads start aboard", aboard > 15 and aboard <= g.capacity, "%d aboard" % aboard)
	# the ports: how many of them can shoot at a man at each angle
	var foe: Soldier = null
	for s in m.soldiers:
		if s.team != g.team and not s.is_vehicle and s.state != Soldier.State.EMBARKED:
			foe = s
			break
	var home := foe.position
	var here := g.position
	g.place(_open_ground(map))
	await _wait(m, 0.2)
	for s in m.soldiers:  # nobody else to shoot at
		if s.team != g.team:
			s.seen_by[g.team] = false
	var line := ""
	var wrong := 0
	for deg in range(-180, 180, 30):
		foe.position = g.position + Vector2.from_angle(deg_to_rad(deg) + g.facing) * 190.0
		foe.seen_by[g.team] = true
		var n := 0
		for i in g.ports.size():
			var s: Soldier = g.ports[i]
			if s != null and not s.mortar and s.pick_target(s.weapon, g.port_pos(i), g.port_dir(i), Giant.PORT_ARC) == foe:
				n += 1
		line += "  %d:%d" % [deg, n]
		wrong += int((absi(deg) < 40 or absi(deg) > 140) and n > 0)
	_say("nobody shoots ahead or astern", wrong == 0, "men able to fire at each angle:" + line)
	foe.position = home
	# the side guns: which can fire at a man at each angle
	line = ""
	wrong = 0
	for deg in range(-180, 180, 45):
		foe.position = g.position + Vector2.from_angle(deg_to_rad(deg) + g.facing) * 230.0
		foe.seen_by[g.team] = true
		var on := []
		for sl in g.slots:
			if sl.part == "":
				continue  # (its nose and tail guns: below)
			if sl.sponson != 0 and g.pick_target(sl.weapon, g._gun_from(sl), g.facing + sl.mid * sl.sponson, sl.arc) == foe:
				on.append(sl.part.trim_prefix("gun_"))
				wrong += int(sl.sponson * deg < 0 and absi(deg) != 180)
			elif sl.sponson * deg > 0 and absi(deg) in [45, 90] and map.los_clear(g._gun_from(sl), foe.aim_point(g._gun_from(sl))):
				on.append("(not %s)" % sl.part)  # it can see him, so it should
				wrong += 1
		line += "  %d:%s" % [deg, "+".join(on)]
	_say("the side guns cover their own side and no other", wrong == 0, line)
	# a man right up against it, all the way round: some gun must cover him
	line = ""
	wrong = 0
	for deg in range(-180, 180, 15):
		var dir := Vector2.from_angle(deg_to_rad(deg))
		var edge := minf(g.length * 0.5 / maxf(absf(dir.x), 0.001), g.width * 0.5 / maxf(absf(dir.y), 0.001))
		foe.position = g.position + (dir * (edge + 20.0)).rotated(g.facing)
		var on := 0
		for sl in g.slots:
			var eye := g._gun_from(sl)
			on += int(sl.sponson != 0 and absf(angle_difference(g.facing + sl.mid * sl.sponson, (foe.position - eye).angle())) <= sl.arc)
		line += "  %d:%d" % [deg, on]
		wrong += int(on == 0)
	_say("some gun covers every spot right beside the hull", wrong == 0, "guns at each angle:" + line)
	foe.position = home
	# across the map, through the objective
	g.place(here)
	var r: Rect2 = map.objective_rect
	var to := Vector2(r.end.x + 180.0, r.get_center().y)
	var walls: int = m.walls_destroyed
	g.go_to(r.get_center(), false)
	var t0: float = m.time
	while m.time - t0 < 200.0 and g.moving or m.time - t0 < 2.0:
		await m.get_tree().physics_frame
	var t1: float = m.time - t0
	_say("drives into the objective", g.hull_gap(r.get_center()) < 0.0, "%.0f s for %.0f px, %d cells of wall flattened" % [t1, here.distance_to(g.position), m.walls_destroyed - walls])
	_say("no walls left under it", g._cells(-8.0).all(func(c): return not map.solid(map.get_t(c)) ))
	g.go_to(to, false)
	t0 = m.time
	while m.time - t0 < 90.0 and g.moving or m.time - t0 < 2.0:
		await m.get_tree().physics_frame
	_say("drives on out of it", g.position.distance_to(to) < 40.0, "%.0f px short after %.0f s" % [g.position.distance_to(to), m.time - t0])
	var under: Array = m.soldiers.filter(func(s): return s != g and s.is_alive() and s.state != Soldier.State.EMBARKED and g.hull_gap(s.position) < -3.0)
	_say("nobody under it", under.is_empty(), str(under.size()))
	# out, and in again
	var men := g.passengers.duplicate()
	g.unload()
	_say("everyone out", g.passengers.is_empty() and g.ports.all(func(p): return p == null))
	await _wait(m, 8.0)
	var stuck := men.filter(func(s): return not map.walkable(map.cell_of(s.position)) or g.hull_gap(s.position) < 0.0)
	_say("all of them on clear ground", stuck.is_empty(), "%d stuck" % stuck.size())
	var sq0: Squad = men[0].squad
	for s in men:
		s.squad.order_board(g)
	t0 = m.time
	while m.time - t0 < 60.0 and g.passengers.size() < men.size():
		await m.get_tree().physics_frame
	_say("back aboard", g.passengers.size() == men.size(), "%d of %d in %.0f s%s" % [g.passengers.size(), men.size(), m.time - t0,
			"".join(men.filter(func(s): return not g.passengers.has(s)).map(func(s): return "; %s at %s, state %d, %d px off" % [s.kind, s.position.round(), s.state, g.hull_gap(s.position)]))])
	g.unload(sq0)
	_say("one squad out alone", g.passengers.size() == men.size() - sq0.members.size() and g.passengers.all(func(s): return s.squad != sq0))
	# the shield
	var gun: Dictionary = GameData.WEAPONS[GameData.VEHICLES.verdict.weapons[0].weapon]
	var hull := g.hp
	var far := g.position + Vector2(0, -300).rotated(g.facing)
	var tank: Soldier = m.soldiers.filter(func(s): return s.kind == "verdict")[0]
	tank.position = far
	var n := 0
	while g.shield.up() and n < 200:
		g.receive_hit(gun, far, tank)
		n += 1
	_say("the shield takes every hit until it collapses", not g.shield.up() and g.hp == hull, "%d hits from the Verdict's gun" % n)
	_say("a side gun works", not g._gun_dead(g.slots[1]))
	# break it, from its left side: the track and guns there, never the far ones
	g.hp = 10000.0
	for k in 600:
		g.receive_hit(gun, far, tank)
	_say("the left track and guns break", g.parts.broken("track_l") and g.parts.broken("gun_fl") and g.parts.broken("gun_rl"))
	_say("the far side doesn't", not g.parts.broken("track_r") and not g.parts.broken("gun_fr") and not g.parts.broken("gun_rr"))
	_say("a broken gun won't fire", g._gun_dead(g.slots.filter(func(s): return s.part == "gun_fl")[0]))
	_say("the turret breaks", g.parts.broken("turret"))
	var was := g.position
	g.go_to(was + Vector2(-200, 0), false)
	await _wait(m, 4.0)
	_say("it can't move", g.position.distance_to(was) < 1.0, ", ".join(g.card_notes()))
	g.hp = 0.5
	var inside := g.passengers.size()
	var lived: Array = g.passengers.duplicate()
	while g.is_alive():
		g.receive_hit(gun, far, tank)
	await _wait(m, 3.0)
	_say("destroyed", map.get_t(map.cell_of(g.position)) == BattleMap.T.WRECK and map.occupied.is_empty(),
			"%d of the %d inside got out" % [lived.filter(func(s): return s.is_alive()).size(), inside])
	m.get_tree().quit()


## Somewhere with a lot of open ground, for a clear view all round.
static func _open_ground(map: BattleMap) -> Vector2:
	var best := Vector2(600, 600)
	var least := INF
	for y in range(16, BattleMap.H - 16, 3):
		for x in range(16, BattleMap.W - 16, 3):
			var n := 0.0
			for dy in range(-12, 13, 2):
				for dx in range(-12, 13, 2):
					n += float(map.get_t(Vector2i(x + dx, y + dy)) != BattleMap.T.OPEN)
			if n < least:
				least = n
				best = map.center_of(Vector2i(x, y))
	return best


static func demo(m: Node) -> void:
	var g := _giant(m)
	_quiet(m)
	for sl in g.slots:
		sl.cooldown = 99999.0
	var at := Vector2.ZERO
	for b in m.map.buildings:
		var c: Vector2 = Vector2(b.position + b.size / 2) * BattleMap.CELL
		if at == Vector2.ZERO or c.distance_to(g.position) < at.distance_to(g.position):
			at = c
	g.place(at - Vector2(230, 0))
	g.go_to(at + Vector2(260, 0), false)
	m.camera.position = at
	print("goliath demo: building at %s" % at)


static func guns(m: Node) -> void:
	_quiet(m)
	var g := _giant(m)
	g.unload()
	var tank: Vehicle = m.soldiers.filter(func(s): return s.kind == "vigil")[0]
	var at := _open_ground(m.map)
	for s in m.soldiers:
		if s != g and s != tank:
			s.position = Vector2(20, 20)
	for y in range(-20, 21):  # (no cover for them)
		for x in range(-20, 21):
			var c: Vector2i = m.map.cell_of(at) + Vector2i(x, y)
			if m.map.in_bounds(c):
				m.map.set_t(c, BattleMap.T.OPEN)
	var foes: Array = m.soldiers.filter(func(s): return s.kind == "brother")
	for v: Vehicle in [g, tank]:
		var other: Vehicle = tank if v == g else g
		if other.is_giant:
			(other as Giant).place(Vector2(200, 1200))
		else:
			other.position = Vector2(200, 1200)
		if v.is_giant:
			(v as Giant).place(at)
		else:
			v.position = at
		v.slots[0].cooldown = 99999.0
		for sl in other.slots:
			sl.cooldown = 99999.0
		for where in [["ahead", 0.0], ["ahead to the side", 0.6], ["beside", PI / 2.0], ["behind to the side", 2.5], ["behind", PI]]:
			for gap in [25.0, 100.0]:
				var dir := Vector2.from_angle(where[1])
				var edge: float = minf(v.length * 0.5 / maxf(absf(dir.x), 0.001), v.width * 0.5 / maxf(absf(dir.y), 0.001))
				for sl in v.slots.slice(1):
					sl.cooldown = 0.5
					sl.target = null
					sl.burst_left = 0
				var hits0: int = m.hits[v.team]
				var wounds := 0.0
				var t0: float = m.time
				while m.time - t0 < 15.0:
					for i in 3:
						var s: Soldier = foes[i]
						if s.hp < 100.0 and m.time > t0:
							wounds += 100.0 - s.hp
						s.state = Soldier.State.READY
						s.hp = 100.0
						s.morale = 1000.0
						s.suppression = 0.0
						s.halt()
						s.position = v.position + (dir * (edge + gap) + dir.orthogonal() * (i - 1) * 18.0).rotated(v.facing)
						s.seen_by[v.team] = true
					await m.get_tree().physics_frame
				print("goliath guns: %s, men %d off %s: %d hits, %.0f wounds" % [v.vdata.name, gap, where[0], m.hits[v.team] - hits0, wounds])
	m.get_tree().quit()


static func shield(m: Node) -> void:
	var g := _giant(m)
	_quiet(m)
	for sl in g.slots:
		sl.cooldown = 99999.0
	var at := Vector2(1290, 770)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shot-at="):
			var xy := a.trim_prefix("--shot-at=").split(",")
			at = Vector2(float(xy[0]), float(xy[1]))
	g.place(at)
	m.camera.position = at
	await _wait(m, 1.0)
	while true:
		g.shield.points = g.shield.most
		g.receive_hit(GameData.WEAPONS.fusion_cannon, at + Vector2(200, -260), null)
		await _wait(m, 1.5)
		for k in 6:
			g.receive_hit(GameData.WEAPONS.mass_carbine, at + Vector2(-60, 300), null)
			await _wait(m, 0.08)
		await _wait(m, 1.02)


static func gallery(m: Node) -> void:
	m.shot_time = INF
	while m.map_view.enabled and not m.map_view.ready_drawn:
		await m.get_tree().process_frame
	await m.get_tree().create_timer(0.3).timeout
	var at := Vector2(1290, 770)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shot-at="):
			var xy := a.trim_prefix("--shot-at=").split(",")
			at = Vector2(float(xy[0]), float(xy[1]))
	for s in m.soldiers:
		s.visible = false
	for i in 4:
		var sq := Squad.new()
		sq.team = 0
		sq.faction = "legion"
		var kind: String = "vigil" if i == 3 else "goliath"
		var v := Vehicle.make(kind)
		v.setup_vehicle(m, sq, 0, kind)
		sq.members.append(v)
		v.position = at + [Vector2(-125, -90), Vector2(125, -90), Vector2(-125, 90), Vector2(125, 70)][i]
		v.turret_angle = [0.0, -0.6, 0.5, 0.0][i]
		if i == 1:
			for sl in v.slots:  # its side guns swung right out
				sl.aim = 1.5 * sl.sponson
		if i == 0:
			v.shield.take(GameData.WEAPONS.ruin_cannon, Vector2(-60, -400))
			v.shield._blows[0][1] = 0.07
		elif i == 1:
			for p in v.parts.parts:
				p.hp = 0.0 if p.id in ["track_l", "turret", "gun_fr"] else p.hp
			v.shield.points = 0.0
			v.shield.down = true
			v.shield.level = 0.0
			v.hp *= 0.4
		elif i == 2:
			v.state = Soldier.State.DEAD
			v.shield.visible = false
		m.units_layer.add_child(v)
	m.paused = true
	await m.get_tree().create_timer(0.4).timeout
	if m.shot_path != "":
		m._take_shot()
