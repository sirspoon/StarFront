class_name Giant
extends Vehicle
## A vehicle many times a tank's size (the Legion's Goliath; anything with "parts" in GameData.VEHICLES).
## What sets it apart, each piece usable by any other giant:
##   - it drives over or through nearly everything and flattens it (BattleMap.flatten, find_giant_path);
##   - it breaks a piece at a time (VehicleParts): no tracks, no moving; no turret, no main gun;
##   - it may have a forcefield (EnergyShield);
##   - it carries several squads, who shoot out of the ports along its sides ("ports").
## Its body is a long box, not a circle: use hull_gap() and aim_point() for how near it is.

const PORT_ARC := PI / 4.0   # a port covers this much either side of straight out
const SHOVE := 90.0          # how fast it pushes men aside (map units a second)
const RAM := {"name": "Ram", "pen": 9, "vdmg": 2, "dmg": 2}  # what it does to a vehicle it drives into, each second

var parts: VehicleParts
var shield: EnergyShield = null
var ports: Array = []         # who is at each firing port (null: nobody): the left side's, then the right's
var _flat_at := Vector2.INF   # where it was when it last flattened what's under it...
var _flat_facing := 0.0       # ...and the way it faced
var _on_at := Vector2.INF     # where it was when the ground under it was last marked as taken
var _rammed := {}             # vehicle -> when it was last rammed
var _smoke_part := 0.0


func setup_vehicle(m: Node, sq: Squad, t: int, kind_id: String) -> void:
	super(m, sq, t, kind_id)
	is_giant = true
	z_index = 3  # over men, walls and roofs
	parts = VehicleParts.new(vdata.parts)
	ports.resize(int(vdata.get("ports", {}).get("count", 0)) * 2)
	if vdata.has("shield"):
		shield = EnergyShield.make(self, vdata.shield, length, width)
	if engine_sound != null:
		engine_sound.pitch_scale = 0.5


# ---------------------------------------------------------------- its shape

func _local(p: Vector2) -> Vector2:
	return (p - position).rotated(-facing)


func aim_point(from: Vector2) -> Vector2:
	var edge := Vector2(length, width) * 0.5 - Vector2(10, 10)
	return position + _local(from).clamp(-edge, edge).rotated(facing)


func hull_gap(p: Vector2) -> float:
	var d := _local(p).abs() - Vector2(length, width) * 0.5
	return Vector2(maxf(d.x, 0.0), maxf(d.y, 0.0)).length() + minf(maxf(d.x, d.y), 0.0)


## It's so long that its middle is far from men right against it: the nearest point of its hull.
func fires_from(p: Vector2) -> Vector2:
	var half := Vector2(length, width) * 0.5
	return position + _local(p).clamp(-half, half).rotated(facing)


func near_boarding(p: Vector2) -> bool:
	return hull_gap(p) <= 30.0


## The cells under it (grow: how far beyond its sides, map units).
func _cells(grow := 0.0) -> Array:
	var hx := length * 0.5 + grow
	var hy := width * 0.5 + grow
	var nx := ceili(hx * 2.0 / 11.0)
	var ny := ceili(hy * 2.0 / 11.0)
	var out := {}
	var ax := Vector2.from_angle(facing)
	var ay := ax.orthogonal()
	for i in nx + 1:
		var p := position + ax * (-hx + 2.0 * hx * i / nx)
		for j in ny + 1:
			out[map.cell_of(p + ay * (-hy + 2.0 * hy * j / ny))] = true
	return out.keys()


# ---------------------------------------------------------------- moving

func can_move() -> bool:
	return not parts.lost("track")


func go_to(p: Vector2, run: bool) -> void:
	if not is_alive():
		return
	if not can_move():
		if team == main.player_team and not main.spectate:
			main.log_message("%s can't move: its track is broken." % squad.name)
		return
	path = map.find_giant_path(position, p)
	path_i = 0
	running = run


func _top_speed() -> float:
	var hurt := 1.0 if parts.worst("track") > 0.5 else 0.7
	return speed * sqrt(map.slope_mult(position, Vector2.from_angle(facing))) * hurt


## Put down here, flattening whatever was there.
func place(p: Vector2) -> void:
	var edge := Vector2(length, width) * 0.5
	position = p.clamp(edge, map.world_size() - edge)
	halt()
	cur_speed = 0.0
	moving = false
	if main.deploying:
		_mark_ground()  # it might be moved again: what's under it only goes down when the battle begins
	else:
		settle()
	queue_redraw()


func settle() -> void:
	map.flatten(_cells())
	_flat_at = position
	_flat_facing = facing
	_mark_ground()
	for k in 40:  # nobody left standing underneath
		shove_aside(0.25)


func _mark_ground() -> void:
	_on_at = position
	map.set_occupied(get_instance_id(), _cells(-6.0))


func tick(dt: float, now: float) -> void:
	super(dt, now)
	if not is_alive():
		return
	if shield != null:
		shield.tick(dt)
	if _on_at.distance_to(position) > (24.0 if moving else 4.0):
		_mark_ground()
	if "--log-giants" in OS.get_cmdline_user_args() and int(now / 20.0) != int((now - dt) / 20.0):  # test aid
		print("GIANT %s at %.0f s: %s, facing %.0f, %.0f/s, hull %.1f, shield %.1f, %d aboard, %s, target %s" % [squad.name, now, position.round(), rad_to_deg(facing), cur_speed,
				hp, shield.points if shield != null else 0.0, passengers.size(), card_notes(), slots[0].target.kind if is_instance_valid(slots[0].target) else "none"])
	_smoke_part -= dt
	if _smoke_part <= 0.0:
		_smoke_part = 0.5
		if visible:
			for p in parts.parts:  # what's broken smokes
				if p.hp <= 0.0:
					main.smoke.burst("hit", position + (p.at as Vector2).rotated(facing), 1, 0.6 if p.id != "turret" else 0.9)


func _drive(dt: float) -> void:
	if not can_move() and path_i < path.size():
		halt()
	var was := facing
	super(dt)
	if moving and absf(angle_difference(was, facing)) > 0.0001 and cur_speed < 0.5:
		_grind()  # turning on the spot sweeps its corners round


func _rolled(step: float) -> void:
	track_phase += step
	_run_over(cur_speed)
	_grind()


## Flatten whatever it has moved on to.
func _grind() -> void:
	if _flat_at.distance_to(position) < 4.0 and absf(angle_difference(_flat_facing, facing)) < 0.03:
		return
	_flat_at = position
	_flat_facing = facing
	var fell := map.flatten(_cells())
	if fell.is_empty():
		return
	main.walls_destroyed += fell.size()
	cur_speed *= pow(0.93, mini(fell.size(), 6))  # each piece of wall holds it back a little
	hull_kick = maxf(hull_kick, 0.35)
	var seen: bool = visible or main.effects_visible_at(position)
	if "--log-guns" in OS.get_cmdline_user_args():
		print("FLATTEN %s: %d cells of wall at %s, %.0f s" % [vdata.name, fell.size(), position.round(), main.time])
	if not seen:
		return
	for c in fell.slice(0, 6):
		main.effects.debris(map.center_of(c), 7)
	main._dust_burst(map.center_of(fell[0]), 1.5)
	main.sfx.play("collapse", map.center_of(fell[0]), 2.0, 0.1)
	main.shake(position, 2.5)


## Everyone in its way is pushed out to the nearest side (called with the men's own spacing check).
func shove_aside(dt: float) -> void:
	for o in main.soldiers:
		if o == self or not o.is_alive() or o.is_giant or o.board_vehicle == self:
			continue
		if o.position.distance_squared_to(position) > length * length:
			continue
		var rel := _local(o.position)
		var hx: float = length * 0.5 + o.radius + 2.0
		var hy: float = width * 0.5 + o.radius + 2.0
		if absf(rel.x) >= hx or absf(rel.y) >= hy:
			continue
		var out_x := hx - absf(rel.x)
		var out_y := hy - absf(rel.y)
		var way := Vector2(signf(rel.x) if rel.x != 0.0 else 1.0, 0) if out_x < out_y else Vector2(0, signf(rel.y) if rel.y != 0.0 else 1.0)
		var to: Vector2 = o.position + way.rotated(facing) * minf(minf(out_x, out_y), SHOVE * dt)
		# (a wall behind him doesn't save him from being pushed, unless he'd be left inside it)
		if map.in_bounds(map.cell_of(to)) and (not map.solid(map.get_t(map.cell_of(to))) or map.solid(map.get_t(map.cell_of(o.position)))):
			o.position = to
		if o.is_vehicle:
			_ram(o)


## It has driven into a vehicle: friends are only nudged along.
func _ram(o: Soldier) -> void:
	if o.team == team or not moving or cur_speed < 4.0 or main.time - float(_rammed.get(o, -99.0)) < 1.0:
		return
	_rammed[o] = main.time
	o.receive_hit(RAM, position, self)
	if visible or o.visible:
		main.effects.spark(o.position)
		main.sfx.play("clang", o.position, 2.0, 0.1)


## Enemies who don't get out from under it in time.
func _run_over(spd: float) -> void:
	if spd < 5.0:
		return
	for s in main.soldiers:
		if s.team == team or s.is_vehicle or not s.is_alive() or main.time - float(crushed.get(s, -99.0)) < 0.6:
			continue
		if hull_gap(s.position) > -4.0:
			continue
		crushed[s] = main.time
		s.add_suppression(30.0, main.time)
		if randf() < 0.45:
			s.take_hit(3.0, self)
			main.decals.add_smear(s.position, Vector2.from_angle(facing), 16.0, Color(s.colors.blood))


# ---------------------------------------------------------------- being hit

func hurt_by(w: Dictionary) -> bool:
	return pen_chance(int(w.get("pen", 0)), parts.thinnest(armour[2])) > 0.0


func receive_hit(w: Dictionary, from_pos: Vector2, from: Soldier) -> bool:
	last_hit_shielded = false
	if not is_alive():
		return false
	var way := _local(from_pos)
	# a strike from above always meets the shield; a man right up against the hull is inside it
	if shield != null and shield.up() and (from == null or not shield.holds(_local(from.position))):
		last_hit_shielded = true
		if shield.take(w, way):
			_shield_down()
		elif visible:
			var at := position + shield.rim(way).rotated(facing)
			var hard := int(w.get("pen", 0)) >= 5
			if shield.buzz():
				main.sfx.play("shield_zap", at, 0.0 if hard else -7.0, 0.12)
				main.light_fx.flash(at, shield.colour, 1.8 if hard else 0.8, 130.0 if hard else 80.0, 0.25)
		return false
	var p := parts.struck(way)
	var arm: int = armour_facing(from_pos) if p.is_empty() else int(p.armour)
	if int(w.get("pen", 0)) >= 5:
		last_hit_t = main.time
	if randf() >= pen_chance(int(w.get("pen", 0)), arm):
		if int(w.get("pen", 0)) >= 4:
			_mark_hit(from_pos, false)
		return false
	_mark_hit(from_pos, true)
	var dmg := float(w.get("vdmg", w.dmg))
	if not p.is_empty():
		if parts.hurt(p, dmg):
			_broke(p)
		dmg *= VehicleParts.TO_HULL
	main.record.harm(self, minf(dmg, hp), from)
	hp -= dmg
	if hp < 0.001:
		_destroy(from)
	return true


func _broke(p: Dictionary) -> void:
	var at := position + (p.at as Vector2).rotated(facing)
	if p.does == "track":
		halt()
	for sl in slots:
		if sl.part == p.id:
			sl.burst_left = 0
			sl.target = null
			sl.flash = 0.0
	if visible:
		main.effects.explosion(at, 22.0)
		main.effects.debris(at, 10)
		main.sfx.play("explosion_small", at, 2.0)
		main.sfx.play("clang", at, 3.0, 0.1)
	if "--autotest" in OS.get_cmdline_user_args():
		print("PART %s: %s broken at %.0f s" % [squad.name, p.name, main.time])
	if team == main.player_team or visible:
		var what: String = {"track": "it can't move", "gun": "out of action"}[p.does]
		main.log_message("[color=#e8c070]%s: %s broken, %s.[/color]" % [squad.name, String(p.name).to_lower(), what])


func _shield_down() -> void:
	if "--autotest" in OS.get_cmdline_user_args():
		print("SHIELD %s down at %.0f s" % [squad.name, main.time])
	if visible:
		main.sfx.play("explosion_big", position, 0.0, 0.05)
		main.light_fx.flash(position, shield.colour, 3.0, 320.0, 0.7)
		for y in spr.get("pylons", []):
			var at: Vector2 = position + (y as Vector2).rotated(facing)
			main.effects.spark(at)
			main.effects.explosion(at, 9.0)
	if team == main.player_team or visible:
		main.log_message("[color=#e8c070]%s: the shield has collapsed![/color]" % squad.name)


func _leave_wreck() -> void:
	map.set_occupied(get_instance_id(), [])
	var cells: Array = _cells(-9.0).filter(func(c): return map.in_bounds(c))
	for c in cells:
		map.set_t(c, BattleMap.T.WRECK)
	map._refresh_cells(cells)
	if shield != null:
		shield.visible = false


func _destroy(from: Soldier) -> void:
	map.set_occupied(get_instance_id(), [])
	ports.fill(null)
	super(from)


## It goes up in a string of explosions.
func blow_up() -> void:
	for k in 9:
		var at := position + Vector2(randf_range(-0.42, 0.42) * length, randf_range(-0.4, 0.4) * width).rotated(facing)
		main.get_tree().create_timer(0.15 + k * 0.22, false).timeout.connect(func():
			main.effects.explosion(at, randf_range(26.0, 52.0))
			main.sfx.play("explosion_big", at, 2.0, 0.1)
			main.light_fx.flash(at, Color(1.0, 0.55, 0.25), 2.6, 200.0, 0.6)
			main.shake(at, 4.0))
	for k in 3:
		var at := position + Vector2(-60.0 + k * 55.0, randf_range(-25, 25)).rotated(facing)
		main.add_fire(at, randf_range(60.0, 90.0))
		main.smoke.add("wreck", at, randf_range(140.0, 200.0), 1.3)
	main.decals.add_scorch(position, 110.0)


# ---------------------------------------------------------------- its guns

func _big_gun() -> bool:
	return true


func _gun_dead(sl: Dictionary) -> bool:
	return sl.part != "" and parts.broken(sl.part)


func _gun_from(sl: Dictionary) -> Vector2:
	if sl.turret:
		return position + (spr.get("turret_at", Vector2.ZERO) as Vector2).rotated(facing)
	return position + (sl.mount as Vector2).rotated(facing)


func _mount_pos(sl: Dictionary) -> Vector2:
	if sl.turret:
		return _gun_from(sl) + Vector2.from_angle(turret_angle) * float(spr.get("muzzle", 60.0))
	return _gun_from(sl) + Vector2.from_angle(_gun_angle(sl)) * 14.0 * float(sl.scale)


## Its great gun picks the spot where a shell does most: armour, or the thick of a crowd, and never
## where it would catch its own side. Its other guns choose like any vehicle's.
func pick_target(w: Dictionary, from: Vector2, mid := 0.0, half := TAU) -> Soldier:
	var blast := float(w.get("blast", 0.0))
	if blast < 50.0:
		return super(w, from, mid, half)
	var best: Soldier = null
	var best_s := 0.0
	var foes: Array = main.soldiers.filter(func(e): return e.team != team and e.is_alive() and e.seen_by[team])
	for e in foes:
		var at: Vector2 = e.aim_point(from)
		var d := from.distance_to(at)
		if d < float(w.get("min_range", 0.0)) or d > float(w.range) or not _safe_shot(at, blast):
			continue
		var s := 6.0 if e.is_vehicle else 0.0
		for o in foes:
			if not o.is_vehicle and o.position.distance_to(at) < blast * 0.8:
				s += 1.0
		s += 4.0 if e == squad.focus else 0.0
		s += 1.5 * (1.0 - absf(angle_difference(turret_angle, (at - from).angle())) / PI) - d / float(w.range)
		if s > best_s and map.los_clear(from, at):
			best = e
			best_s = s
	return best


## None of its own side near enough to be caught by a shell there?
func _safe_shot(at: Vector2, blast: float) -> bool:
	for o in main.soldiers:
		if o.team == team and o.is_alive() and not o.is_giant and o.position.distance_to(at) < blast + 12.0:
			return false
	return true


# ---------------------------------------------------------------- its passengers

func take_aboard(s: Soldier) -> void:
	super(s)
	if s.carrier != self or ports.is_empty():
		return
	# to a free port, filling both sides evenly from the middle out
	var n := ports.size() / 2
	var men := [0, 0]
	for i in ports.size():
		men[i / n] += int(ports[i] != null)
	var side := 0 if men[0] <= men[1] else 1
	for k in n:
		var i: int = side * n + n / 2 + ((k + 1) / 2) * (1 if k % 2 == 1 else -1)
		if ports[i] == null:
			ports[i] = s
			s.position = port_pos(i)
			return


func port_pos(i: int) -> Vector2:
	var pd: Dictionary = vdata.ports
	var n := ports.size() / 2
	return position + Vector2(float(pd.x) + float(pd.step) * (i % n), float(pd.y) * (-1.0 if i < n else 1.0)).rotated(facing)


## The way port i looks: straight out of its side.
func port_dir(i: int) -> float:
	return facing + (-PI / 2.0 if i < ports.size() / 2 else PI / 2.0)


## Called by each passenger as he takes his turn: he stands at his port and shoots out of it.
func man_port(s: Soldier, dt: float, now: float) -> void:
	var i := ports.find(s)
	if i < 0:
		s.position = position
		return
	s.position = port_pos(i)
	s.fight_from_port(dt, now, port_dir(i), PORT_ARC)


## A spot to climb out at, along either side or behind, that isn't blocked.
func _exit_point() -> Vector2:
	for k in 12:
		var side := 1.0 if randf() < 0.5 else -1.0
		var p := Vector2(randf_range(-0.45, 0.4) * length, side * (width * 0.5 + randf_range(14.0, 34.0)))
		if randf() < 0.25:
			p = Vector2(-length * 0.5 - randf_range(14.0, 34.0), randf_range(-0.4, 0.4) * width)
		var at := position + p.rotated(facing)
		if map.walkable(map.cell_of(at)) and not map.is_hot(map.cell_of(at)):
			return at
	return map.center_of(map.nearest_cool(position + Vector2(0, width * 0.5 + 20.0).rotated(facing)))


## Everyone out (or just one squad): each squad down one side, the first on the side nearest the enemy's.
func unload(only: Squad = null) -> void:
	if passengers.is_empty() or not is_alive():
		return
	var foe: Soldier = main.nearest_seen_enemy(team, position)
	var lee := 1.0  # the side away from the enemy: they get out in its shelter
	if foe != null and _local(foe.position).y > 0.0:
		lee = -1.0
	var out: Array = []
	for s in passengers:
		if not out.has(s.squad) and (only == null or s.squad == only):
			out.append(s.squad)
	for k in out.size():
		var sq: Squad = out[k]
		var x := (0.24 - 0.25 * (k % 3)) * length
		var side := lee if k < 3 else -lee
		var door := position + Vector2(x, side * (width * 0.5 + 16.0)).rotated(facing)
		for s in passengers.filter(func(m): return m.squad == sq):
			passengers.erase(s)
			ports[ports.find(s)] = null
			s.state = State.READY
			s.visible = true
			s.carrier = null
			s.facing = facing + side * PI / 2.0
			var at := door + Vector2(randf_range(-20, 20), randf_range(0, 14) * side).rotated(facing)
			s.position = at if map.walkable(map.cell_of(at)) else map.center_of(map.nearest_cool(at))
		sq.focus = null
		sq.order_move(map, door + Vector2(0, side * 34.0).rotated(facing), false)
		if team == main.player_team:
			main.log_message("%s has left %s." % [sq.name, squad.name])


## For the unit card.
func card_notes() -> Array[String]:
	var out: Array[String] = []
	if shield != null:
		out.append("Shield %d%%" % ceili(100.0 * shield.points / shield.most) if shield.up() else "Shield collapsed")
	for p in parts.parts:
		if p.hp <= 0.0:
			out.append(p.name + " broken")
	return out


# ---------------------------------------------------------------- drawing

func _draw() -> void:
	var kick := -Vector2.from_angle(facing) * hull_kick * 1.6
	var outlined := TroopOutline.shows(self)
	var dead := state == State.DEAD
	var hull_name := vkind + ("_wreck" if dead else "_hull")
	var turret_name := vkind + ("_wreck_turret" if dead else ("_hurt_turret" if parts.broken("turret") else "_turret"))
	if outline:
		outline.visible = outlined
		turret_outline.visible = outlined
	if hull_shadow:
		hull_shadow.place(hull_name, spr.hull, kick, facing)
	draw_set_transform(kick, facing, Vector2.ONE)
	if dead and main._dot_tex != null:
		draw_texture_rect(main._dot_tex, Rect2(-length, -length * 0.8, length * 2.0, length * 1.6), false, Color(0.03, 0.03, 0.02, 0.6))
	if outlined:
		outline.place(hull_name, spr.hull, TroopOutline.color_for(self), kick, facing)
		turret_outline.place(turret_name, spr.turret, TroopOutline.color_for(self), _turret_at(kick), turret_angle)
	elif not dead and squad.selected:
		draw_rect(Rect2(-length * 0.5 - 8, -width * 0.5 - 7, length + 18, width + 14), Color(0.45, 1.0, 0.45, 0.85), false, 1.5)
	draw_texture_rect(sprite_tex(hull_name), spr.hull, false)
	if not dead:
		_draw_sides()
		_draw_damage(length, width)
		for sl in slots:
			if not sl.turret:
				if _gun_dead(sl):
					draw_circle(sl.mount, 8.0, Color(0.03, 0.03, 0.025, 0.75))
					draw_circle(sl.mount, 4.0, Color(0, 0, 0, 0.9))
				else:
					_draw_mount(sl)
		_draw_port_flashes()
		if shield != null and not shield.up():
			for y in spr.pylons:
				draw_circle(y, 4.4, Color(0.05, 0.04, 0.03, 0.85))
	# the turret, its shadow on the deck first
	var at := _turret_at(kick)
	var tex := sprite_tex(turret_name)
	draw_set_transform(at + Vector2(6, 7.5), turret_angle, Vector2.ONE)
	draw_texture_rect(tex, spr.turret, false, Color(0, 0, 0, 0.5))
	if turret_shadow:
		turret_shadow.place(turret_name, spr.turret, at, turret_angle)
	draw_set_transform(at, turret_angle, Vector2.ONE)
	draw_texture_rect(tex, spr.turret, false)
	draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	if shield != null:
		shield.place(kick, facing)
	if not dead:
		_draw_bars()


## Its tracks: the strips along its sides, for how far they've rolled (or the broken ones).
func _draw_sides() -> void:
	var tex := sprite_tex(vkind + "_tracks")
	var r: Rect2 = spr.hull
	var h := float(tex.get_height()) / 10.0
	var f := int(fposmod(track_phase, spr.pitch) / float(spr.pitch) * 4.0) % 4
	for k in 2:
		var gone := parts.broken("track_l" if k == 0 else "track_r")
		var row := (4 if gone else f) * 2 + k
		if row < 2:
			continue  # (as in the hull's own picture)
		var y: float = r.position.y if k == 0 else r.end.y - float(spr.strip)
		draw_texture_rect_region(tex, Rect2(r.position.x, y, r.size.x, spr.strip), Rect2(0, row * h, tex.get_width(), h).grow_individual(0, -0.5, 0, -0.5))


func _draw_port_flashes() -> void:
	for i in ports.size():
		if ports[i] != null and ports[i].flash > 0.0:
			var p := _local(port_pos(i))
			var tip := p + Vector2.from_angle(ports[i].facing - facing) * 5.0
			draw_line(p, tip, Color(0.12, 0.12, 0.11), 1.6)
			draw_circle(tip, 3.4, Color(1.0, 0.75, 0.4, 0.8))


func _draw_bars() -> void:
	var shown: bool = squad.selected or hp < max_hp or (shield != null and shield.points < shield.most)
	var top := -length * 0.5 - 14.0
	if shown:
		var bw := 110.0
		if shield != null and shield.up():
			draw_rect(Rect2(-bw * 0.5, top - 7.0, bw, 4), Color(0.1, 0.06, 0.04))
			draw_rect(Rect2(-bw * 0.5, top - 7.0, bw * shield.points / shield.most, 4), shield.colour)
		draw_rect(Rect2(-bw * 0.5, top, bw, 5), Color(0.1, 0.05, 0.04))
		draw_rect(Rect2(-bw * 0.5, top, bw * maxf(hp, 0.0) / max_hp, 5), Color(0.85, 0.7, 0.35))
	if team == main.player_team or main.autotest or main.spectate:
		var lines: Array[String] = []
		if not passengers.is_empty():
			lines.append("%d aboard" % passengers.size())
		if not can_move():
			lines.append("Can't move")
		if parts.broken("turret"):
			lines.append("Main gun out")
		for k in lines.size():
			draw_string(ThemeDB.fallback_font, Vector2(-52, length * 0.5 + 18 + k * 13), lines[k], HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(0.9, 0.85, 0.7) if k == 0 and not passengers.is_empty() else Color(1.0, 0.6, 0.35))
