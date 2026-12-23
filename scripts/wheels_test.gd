class_name WheelsTest
extends RefCounted
## Test aids for vehicles on wheels (--test-wheels, --demo-wheels, both with --autotest --side=sworn).

const TRIPS := 40


static func _buggies(main: Node) -> Array:
	main.ais.clear()
	main.start_counts = [-100, -100]  # nobody can win
	await main.get_tree().create_timer(0.3).timeout
	return main.soldiers.filter(func(s): return s.is_vehicle and s.wheels != null)


## Out of the way, and the two sides out of each other's.
static func _corner(s: Soldier) -> Vector2:
	return Vector2(40, 40) if s.team == 0 else Vector2(BattleMap.W, BattleMap.H) * BattleMap.CELL - Vector2(40, 40)


## Sends each buggy on random trips, near and far, with nobody fighting, and prints how many it finished, how
## tightly it ever turned for the distance it rolled, and how often it had to plan a manoeuvre or shuffle.
static func run(main: Node) -> void:
	var cars: Array = await _buggies(main)
	if cars.is_empty():
		print("WHEELS no wheeled vehicles here (try --side=sworn)")
		return
	for s in main.soldiers:
		if not s in cars:
			s.position = _corner(s)
			s.halt()
			s.cooldown = 1e9
	var rng := RandomNumberGenerator.new()
	rng.seed = main.map.map_seed
	var log: Array = cars.map(func(v): return {"to": v.position, "t": 0.0, "trips": 0, "late": 0, "missed": 0, "at": v.position, "f": v.facing})
	var spun := 0.0     # radians turned without rolling, outside a shuffle
	var tightest := INF
	var slowest := 0    # the longest planning took, microseconds
	var walls := 0
	while log.any(func(e): return e.trips < TRIPS):
		await main.get_tree().process_frame
		for i in cars.size():
			var v: Vehicle = cars[i]
			var e: Dictionary = log[i]
			v.slots[0].cooldown = 1e9
			v.hp = 1e6  # (a strike could still come down on it)
			var turned := absf(wrapf(v.facing - e.f, -PI, PI))
			var rolled: float = v.position.distance_to(e.at)
			if v.wheels.shuffle <= 0.0 and turned > 0.002 and v.moving:
				if rolled < 0.05:
					spun += turned
				elif rolled > 0.5:
					tightest = minf(tightest, rolled / turned)
			if not main.map.vehicle_can_be_at(main.map.cell_of(v.position)):
				walls += 1
			e.at = v.position
			e.f = v.facing
			var there: bool = v.path_i >= v.path.size()
			if e.trips >= TRIPS or (not there and main.time - e.t < 60.0):
				continue
			if not there:
				e.late += 1
				print("WHEELS late: at %s facing %.1f, for %s, path left %d" % [v.position.round(), v.facing, e.to.round(), v.path.size() - v.path_i])
			elif v.position.distance_to(e.to) > 45.0:
				e.missed += 1
			e.trips += 1
			var c := Vector2i(-1, -1)
			while not main.map.vehicle_can_be_at(c):
				c = main.map.cell_of(v.position + Vector2.from_angle(rng.randf() * TAU) * (rng.randf_range(20, 120) if e.trips % 2 == 0 else rng.randf_range(120, 600)))
			e.to = main.map.center_of(c)
			e.t = main.time
			v.go_to(e.to, rng.randf() < 0.5)
			var t := Time.get_ticks_usec()
			v.wheels._plan()
			slowest = maxi(slowest, Time.get_ticks_usec() - t)
	print("WHEELS trips=%d late=%d missed=%d plans=%d shuffles=%d spun=%.2f tightest=%.0f slowest_plan=%.1f ms wall_frames=%d time=%.0f s" % [
			cars.size() * TRIPS, log.reduce(func(n, e): return n + e.late, 0), log.reduce(func(n, e): return n + e.missed, 0),
			cars.reduce(func(n, v): return n + v.wheels.plans, 0), cars.reduce(func(n, v): return n + v.wheels.shuffles, 0),
			spun, tightest, slowest / 1000.0, walls, main.time])
	main.get_tree().quit()


## The middle of the clearest 24 x 16 cells on the map.
static func _roomy(map: BattleMap) -> Vector2:
	var best := -1
	var at := Vector2i.ZERO
	for x in range(13, BattleMap.W - 13, 2):
		for y in range(9, BattleMap.H - 9, 2):
			var n := 0
			for dx in range(-12, 13, 2):
				for dy in range(-8, 9, 2):
					n += int(map.vehicle_can_be_at(Vector2i(x + dx, y + dy)))
			if n > best:
				best = n
				at = Vector2i(x, y)
	return map.center_of(at)


## The buggies on the most open ground there is with the camera on them (--shot-at, --shot-zoom, --shot-nohud): sent ahead, back
## past where they started, to the side and a short way behind, over and over.
static func demo(main: Node) -> void:
	var cars: Array = await _buggies(main)
	var at := _roomy(main.map)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shot-at="):
			var xy := a.trim_prefix("--shot-at=").split(",")
			at = Vector2(float(xy[0]), float(xy[1]))
	main.hud.visible = not "--shot-nohud" in OS.get_cmdline_user_args()
	for s in main.soldiers:
		if not s in cars:
			s.position = _corner(s)
			s.halt()
	for i in cars.size():
		cars[i].position = at + Vector2(-100, (i - 1) * 75)
		cars[i].facing = 0.0
	var spots := [Vector2(120, 0), Vector2(-120, 0), Vector2(-60, 0), Vector2(-60, 60), Vector2(100, 40), Vector2(20, 40)]
	var k := 0
	while true:
		for i in cars.size():
			cars[i].go_to(at + spots[k % spots.size()] + Vector2(0, (i - 1) * 75), k % 2 == 0)
		k += 1
		var t: float = main.time
		while main.time - t < 4.5:
			await main.get_tree().process_frame
			main.camera.position = at
			main.camera.zoom = Vector2(main.shot_zoom, main.shot_zoom)
