class_name SponsonTest
extends RefCounted
## Test aid for the tanks' sponson guns (--test-sponsons, with --autotest; headless is fine).


## Stands one enemy at different angles round each side's tank, with nobody else about, and prints which
## sponson guns fired at him, whether each kept to its own side.
static func run(main: Node) -> void:
	main.ais.clear()
	main.start_counts = [-100, -100]  # nobody can win
	await main.get_tree().create_timer(0.3).timeout
	var right := 0
	var wrong := 0
	for team in 2:
		var tank: Vehicle = null
		var man: Soldier = null
		for s in main.soldiers:
			if s.is_vehicle and s.team == team and s.role == "tank" and tank == null:
				tank = s
			elif not s.is_vehicle and s.team != team and s.state != Soldier.State.EMBARKED and man == null:
				man = s
		if tank == null or man == null:
			print("SPONSON no tank on side %d" % team)
			continue
		var c := _open_ground(main.map)
		for deg in [0, 45, 90, 135, 180, -135, -90, -45]:
			var fired := {}
			await _hold(main, tank, man, c, deg_to_rad(deg), 6.0, fired)
			var ok: bool = fired.has(1) == (deg >= 0 and deg <= 135) and fired.has(-1) == (deg <= 0 and deg >= -135)
			right += int(ok)
			wrong += int(not ok)
			print("SPONSON %s, man at %4d degrees: right gun %s, left gun %s  %s" % [tank.vdata.name, deg,
					fired.has(1), fired.has(-1), "ok" if ok else "WRONG"])
		# too far for them
		var far := {}
		await _hold(main, tank, man, c, PI / 2.0, 6.0, far, 360.0)
		right += int(far.is_empty())
		wrong += int(not far.is_empty())
		print("SPONSON %s, man out of range: fired %s  %s" % [tank.vdata.name, not far.is_empty(), "ok" if far.is_empty() else "WRONG"])
	print("SPONSON test: %d right, %d wrong" % [right, wrong])
	main.get_tree().quit()


## Somewhere a tank can see all round.
static func _open_ground(map: BattleMap) -> Vector2:
	var best := Vector2.ZERO
	var most := -1
	for x in range(360, BattleMap.W * BattleMap.CELL - 360, 48):
		for y in range(360, BattleMap.H * BattleMap.CELL - 360, 48):
			var n := 0
			for k in 8:
				var way := Vector2.from_angle(k * TAU / 8.0)
				n += int(map.los_clear(Vector2(x, y), Vector2(x, y) + way * 100.0))
				n += int(k == 2 and map.los_clear(Vector2(x, y), Vector2(x, y) + way * 340.0))
			if n > most:
				most = n
				best = Vector2(x, y)
	return best


static func _hold(main: Node, tank: Vehicle, man: Soldier, c: Vector2, ang: float, secs: float, fired: Dictionary, off := 100.0) -> void:
	var until: float = main.time + secs
	for sl in tank.slots:
		sl.cooldown = 0.5
		sl.burst_left = 0
		sl.target = null
		sl.flash = 0.0
	while main.time < until:
		tank.position = c
		tank.facing = 0.0
		tank.path.clear()
		tank.shaken = 0.0
		tank.hp = 1e6
		man.hp = 1e6
		man.morale = 100.0
		man.path.clear()
		man.position = c + Vector2.from_angle(ang) * off
		man.seen_by[tank.team] = true
		for s in main.soldiers:
			if s != tank and s != man:
				s.position = Vector2(20, 20) if s.team == 0 else Vector2(BattleMap.W, BattleMap.H) * BattleMap.CELL - Vector2(20, 20)
				s.path.clear()
				s.cooldown = 1e9
				if s.is_vehicle:
					for sl in s.slots:
						sl.cooldown = 1e9
		for sl in tank.slots:
			if sl.sponson != 0 and sl.flash > 0.0:
				fired[sl.sponson] = true
		await main.get_tree().process_frame
