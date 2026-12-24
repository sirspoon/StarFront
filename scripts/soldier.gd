class_name Soldier
extends Node2D
## One trooper. Walks its path, fires at enemies it can see, and reacts to
## incoming fire through suppression (short term) and morale (long term).

enum State { READY, PINNED, ROUTING, DEAD, FLED, EMBARKED }

var main: Node
var map: BattleMap
var squad: Squad
var team := 0
var faction := ""
var kind := ""
var data: Dictionary
var weapon: Dictionary
var colors: Dictionary

var hp := 1.0  # wounds left; may be a fraction
var max_hp := 1.0
var armor := 0.0
var speed := 40.0
var radius := 7.0
var nerve := 1.0
var is_leader := false
var morale := 60.0
var max_morale := 60.0
var suppression := 0.0
var state := State.READY

var path := PackedVector2Array()
var path_i := 0
var running := false
var moving := false
var facing := 0.0
var cooldown := 0.0
var burst_left := 0
var burst_timer := 0.0
var burst_target: Soldier = null
var last_hit_time := -99.0
var last_fire_time := -99.0
var flash := 0.0
var walk := 0.0
var seen_by := [true, true]
var is_vehicle := false
var last_hit_shielded := false  # the last shot at it was stopped by a forcefield
var is_giant := false     # several times a tank's size: see Giant
var stall := 0.0      # seconds since his progress was last checked while walking
var want_step := 0.0  # how far he should have got in that time
var stalls := 0       # checks in a row that found him held up
var squeeze := 0.0    # squeezing past squad-mates (not pushed apart) for this long
var progress_from := Vector2.ZERO
var wait_for_squad := false  # got ahead of slower squad-mates: pausing for them
var in_cover := false      # crouched behind cover facing the threat
var in_trench := false     # standing in a trench: he never lies down in one
var behind_low := false    # waist-high cover between him and the threat
var corner_cover := false  # a wall or wreck between him and the threat (leans out to fire)
var posture := "stand"     # stand, crouch or prone (how he's drawn, and how hard he is to hit)
var lean := 0.0            # leaning out round cover to fire: -1..1 sideways
var lean_side := 1.0
var peek_t := 0.0          # leaning out round cover to shoot, for this long
var strength := 1         # how much this unit counts towards its side's strength
var board_vehicle = null  # carrier this soldier is walking to
var carrier = null        # carrier this soldier is riding in
# close combat
const CHARGE_RANGE := 130.0   # assault troops rush enemies this close
var melee: Dictionary = {}
var charger := false          # assault troops: charge into close combat
var melee_target: Soldier = null
var in_melee := false         # locked in a fight at arm's length
var melee_cd := 0.0
var sword: Swordplay = null   # how he handles his blade, if he has one (for drawing)
var swing := 0.0              # 1 just after a blow, fading (for drawing)
var charging: Soldier = null  # the enemy he's rushing at
var charge_check := 0.0
var charge_fresh := false     # the first blow after a charge lands harder
var resume_to = null          # where he was going before he charged
var grenades := {}            # grenades he carries: kind -> how many
# heavy weapons
const SETUP_TIME := 2.5       # seconds to set a heavy gun up
const ARC := 1.3              # once set up it covers this far either side (radians) without moving it
var heavy := false            # carries a heavy gun (the loader takes it over if the gunner falls)
var setup_t := 0.0            # 0..1: how far the gun is set up
var gun_taken := false        # he fell and another man has his heavy gun now
var mortar := false           # crews a mortar (fired by the squad, see Mortars)
var mortar_set := 0.0         # 0..1: how far the mortar is set up (base plate down, laid)
var deploy_dir := 0.0         # the way it was set up facing
const MAG := 5                # long bursts in a load of ammunition
const RELOAD := 3.0           # seconds for the loader to change it...
const RELOAD_ALONE := 7.5     # ...or for the gunner on his own
var ammo := MAG               # bursts left in the current load
var reload_t := 0.0           # reloading: seconds of work left (at the loader's pace)


func setup(m: Node, sq: Squad, t: int, kind_id: String) -> void:
	main = m
	map = m.map
	squad = sq
	team = t
	kind = kind_id
	faction = sq.faction
	data = GameData.SOLDIERS[kind_id]
	colors = GameData.FACTIONS[faction]
	weapon = GameData.WEAPONS[data.weapon]
	melee = GameData.MELEE[data.get("melee", "gun_butt")]
	charger = data.get("charger", false)
	sword = Swordplay.make(self)
	grenades = data.get("grenades", {}).duplicate()
	heavy = data.get("heavy", false)
	mortar = data.get("mortar", false)
	hp = data.hp
	max_hp = hp
	armor = data.armor
	speed = data.speed * randf_range(0.93, 1.07)
	radius = data.radius
	nerve = data.nerve
	is_leader = data.get("leader", false)
	max_morale = data.morale
	morale = max_morale * randf_range(0.85, 1.0)
	cooldown = randf_range(0.0, 1.5)
	if body_sprite() != null:
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		sun_shadow = SunShadow.make(self)
		if heavy or mortar or data.get("loader", false):
			gun_shadow = SunShadow.make(self)  # the heavy gun's (or mortar's), once it's set up
		outline = TroopOutline.make(self)
		if heavy or mortar or data.get("loader", false):
			gun_outline = TroopOutline.make(self)


static var _sprite_cache := {}
const RAIDER_COAT := Color(0.33, 0.25, 0.19)
const OATHBLADE_BONE := Color(0.62, 0.56, 0.44)
const SPRITE_PX := 7.0  # baked soldier images have 7 pixels to a map unit

## A baked image with its normal map (so the battle's lights shade it as it turns), loaded once.
static func sprite_tex(name: String) -> CanvasTexture:
	if _sprite_cache.has(name):
		return _sprite_cache[name]
	var t: CanvasTexture = null
	var path := "res://sprites/%s.png" % name
	if ResourceLoader.exists(path):
		t = CanvasTexture.new()
		t.diffuse_texture = load(path)
		var npath := "res://sprites/%s_n.png" % name
		if Settings.on("normals", true) and ResourceLoader.exists(npath):
			t.normal_texture = load(npath)
		t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_sprite_cache[name] = t
	return t


## His baked body image (tools/sprites/infantry.py): a loader who has taken over the heavy gun
## shows as its gunner. Null when there is none (or --no-sprites).
func body_sprite() -> CanvasTexture:
	if "--no-sprites" in OS.get_cmdline_user_args():
		return null
	return sprite_tex(body_sprite_name())


func body_sprite_name() -> String:
	var n := "soldier_" + (gunner_kind() if heavy else kind)
	if mortar and mortar_set >= 0.5 and sprite_tex(n + "_set") != null:
		if drawn_posture() == "prone" and sprite_tex(n + "_prone_set") != null:
			return n + "_prone_set"
		return n + "_set"  # back from his set-up mortar (it's drawn on its own)
	if drawn_posture() == "prone" and sprite_tex(n + "_prone") != null:
		return n + ("_prone_set" if heavy and setup_t > 0.0 else "_prone")
	if heavy and setup_t > 0.0:
		return n + "_set"
	if drawn_posture() == "rise" and sprite_tex(n + "_rise") != null:
		return n + "_rise"
	return n + ("_crouch" if drawn_posture() == "crouch" and sprite_tex(n + "_crouch") != null else "")


## Kneeling with his own image, legs and all (behind a set-up weapon he always kneels).
func kneel_sprite() -> bool:
	var n := body_sprite_name()
	return n.ends_with("_crouch") or n.ends_with("_rise") or (n.ends_with("_set") and not n.contains("_prone"))


## Lying down with his own image (body_sprite_name ends in _prone): it is drawn unsquashed.
func prone_sprite() -> bool:
	return drawn_posture() == "prone" and body_sprite_name().contains("_prone")


## His lying-down picture (without a set-up gun).
func prone_name() -> String:
	return "soldier_" + (gunner_kind() if heavy else kind) + "_prone"


## Getting up from the ground, for drawing: rise_t runs from 0 to 1. He draws his knees up beside
## him, lifts his chest over them (his "rise" picture), is up on one knee for a moment, then stands
## (or stays there, in cover). For everything but the drawing and his speed he's up at once.
const RISE_TIME := 0.9
const GATHERED := 0.36  # his knees are drawn up; the next picture fades in from here...
const LIFTS := 0.44     # ...and has taken over
const KNEELS := 0.68    # the same for the kneeling one
const STANDS := 0.86    # and he straightens up
const FADE := 0.08      # how long a picture takes to fade in over the last, and the last then to go


## How he's drawn: his posture, but for a man still on his way up ("rise": halfway).
func drawn_posture() -> String:
	if rise_t >= 1.0 or posture == "prone":
		return posture
	return "prone" if rise_t < LIFTS else "rise" if rise_t < KNEELS else "crouch" if rise_t < STANDS else posture


func is_rising() -> bool:
	return rise_t < LIFTS and posture != "prone"


## How far he has gathered himself to get up (0 to 1).
func gather() -> float:
	return clampf(rise_t / GATHERED, 0.0, 1.0)


func _update_rise(was: String, dt: float) -> void:
	if posture == "prone" or state == State.EMBARKED:
		rise_t = 1.0
	elif was == "prone" and setup_t <= 0.0 and mortar_set < 0.5 and body_sprite() != null:
		rise_t = 0.0
	elif rise_t < 1.0 and crawl_t <= 0.0:  # (out of his crawl first)
		rise_t = minf(1.0, rise_t + dt / (RISE_TIME * (0.6 if in_melee else 1.0)))


## As one stage of getting up gives way to the next: the next picture fading in over him, or the
## last one going from under him.
func _draw_rise_fade(over: bool) -> void:
	if rise_t >= 1.0 or posture == "prone":
		return
	if over:
		for next in [[LIFTS, "_rise"], [KNEELS, "_crouch"]]:
			if rise_t < next[0] and rise_t > next[0] - FADE:
				_draw_rise_picture(next[1], 1.0 - (next[0] - rise_t) / FADE)
	else:
		for last in [[LIFTS, "_prone"], [KNEELS, "_rise"], [STANDS, "_crouch"]]:
			if rise_t >= last[0] and rise_t < last[0] + FADE and (last[0] < STANDS or posture == "stand"):
				_draw_rise_picture(last[1], 1.0 - (rise_t - last[0]) / FADE)


func _draw_rise_picture(which: String, alpha: float) -> void:
	var t := sprite_tex(prone_name().replace("_prone", which))
	if t == null:
		return
	if which == "_prone":
		draw_mesh(Crawl.rise_mesh(Crawl.build_for(self), 1.0, Crawl.Layer.BODY), t, Transform2D(), Color(1, 1, 1, alpha))
	else:
		draw_texture_rect(t, sprite_rect(t), false, Color(1, 1, 1, alpha))


## How far into the crawling movement he's drawn: 0 (lying still) to Crawl.LEVELS.
func crawl_level() -> int:
	if crawl_t <= 0.0 or drawn_posture() != "prone" or not is_alive() or body_sprite_name() != prone_name() or body_sprite() == null:
		return 0
	return ceili(crawl_t * Crawl.LEVELS)


## The picture he's to be drawn with bent into his crawl, or as he gets up (null: lying still, draw it as it is).
func _crawl_mesh(layer: Crawl.Layer) -> ArrayMesh:
	var level := crawl_level()
	if level == 0 and is_rising() and gather() > 0.0 and body_sprite_name() == prone_name():
		return Crawl.rise_mesh(Crawl.build_for(self), gather(), layer)
	if level == 0:
		return null
	var b := Crawl.build_for(self)
	return Crawl.mesh_for(b, Crawl.step_at(b, walk), level, layer)


## Where a body image is drawn: lying-down images reach further back, for their legs
## (tools/sprites/infantry.py rect, PRONE_X0).
func sprite_rect(tex: CanvasTexture, prone_img := false) -> Rect2:
	return Rect2(Vector2((-3.7 if prone_img else -2.3) * radius, -1.45 * radius), tex.diffuse_texture.get_size() / SPRITE_PX)


## The kind whose images a heavy gun's crewman uses (a loader who takes the gun over shows as its gunner).
func gunner_kind() -> String:
	return "hw_gunner_s" if faction == "sworn" else "hw_gunner"


## How far forward of him a set-up heavy gun stands (tools/sprites/infantry.py DEPLOY_BACK, DEPLOY_FWD).
func deploy_gap() -> float:
	return 0.5 * radius + 1.5


var sun_shadow: SunShadow = null
var crawl_t := 0.0  # how far into the crawling movement he is (eases in and out as he starts and stops)
var rise_t := 1.0   # getting up from the ground: 0 just starting, 1 up (see RISE_TIME)
var crawl_build: Crawl.Build = null
var crawl_build_heavy := false
var posture_lock := ""  # test aid (--gallery-pose): holds him in this posture
var gun_shadow: SunShadow = null
var outline: TroopOutline = null      # the "Troop outlines" option
var gun_outline: TroopOutline = null  # the same for a set-up heavy gun or mortar
const SHADOW_HEIGHT := 0.3  # men are drawn far bigger than life beside the vehicles: their shadows aren't


func is_alive() -> bool:
	return state <= State.ROUTING


func is_effective() -> bool:
	return state == State.READY or state == State.PINNED


## Still in the fight: on the field and steady, or riding in a carrier.
func is_present() -> bool:
	return is_effective() or state == State.EMBARKED


func muzzle_pos() -> Vector2:
	return exposed_pos() + Vector2.from_angle(facing) * (radius + 9.0)


## Leaning out round cover: how far his body is shifted sideways.
func lean_offset() -> Vector2:
	return Vector2.from_angle(facing).orthogonal() * lean * radius * 1.9


## Where he can be seen and shot from: his position, or where he's leaning out to.
func exposed_pos() -> Vector2:
	return position + lean_offset() if lean != 0.0 else position


## The point of him to shoot at from `from` (for something huge, the nearest part of it).
func aim_point(_from: Vector2) -> Vector2:
	return exposed_pos()


## How far p is from his side (negative: inside).
func hull_gap(p: Vector2) -> float:
	return position.distance_to(p) - radius


## Where fire on p is reckoned from, for how near and how well covered he is.
func fires_from(_p: Vector2) -> Vector2:
	return position


func go_to(p: Vector2, run: bool) -> void:
	if not is_alive() or state == State.ROUTING:
		return
	if map.is_hot(map.cell_of(p)):
		p = map.center_of(map.nearest_cool(p))  # not onto molten ground: beside it
	path = map.find_path(position, p)
	path_i = 0
	running = run
	wait_for_squad = false
	if state == State.PINNED:
		# an order steadies a man: "Move! Keep with us!"
		suppression = maxf(0.0, suppression - 15.0)
		morale = minf(max_morale, morale + 4.0)


func halt() -> void:
	path = PackedVector2Array()
	path_i = 0


## Standing on molten ground? Then he gets off it, whatever he was told, and doesn't crawl.
func on_hot_ground() -> bool:
	return not map.hot.is_empty() and map.is_hot(map.cell_of(position))


## Molten ground: if he's stopped on it he runs to the nearest cool spot; if his way leads
## across it he looks for a way round.
func avoid_heat() -> void:
	if path_i >= path.size():
		if on_hot_ground() and state != State.ROUTING:
			path = map.find_path(position, map.center_of(map.nearest_cool(position)))
			path_i = 0
		return
	for i in range(path_i, path.size()):
		if map.is_hot(map.cell_of(path[i])):
			var end := path[path.size() - 1]
			if map.is_hot(map.cell_of(end)):
				end = map.center_of(map.nearest_cool(end))
			path = map.find_path(position, end)
			path_i = 0
			return


# ---------------------------------------------------------------- simulation

func tick(dt: float, now: float) -> void:
	if state == State.EMBARKED:
		if carrier.is_giant:
			carrier.man_port(self, dt, now)
		else:
			position = carrier.position
		return
	if not is_alive():
		return
	if board_vehicle != null and state == State.READY:
		_try_board()
	flash = maxf(0.0, flash - dt)
	# when idle, watch the way the squad was told to look
	if heavy and setup_t > 0.0 and not moving and burst_left == 0 and flash <= 0.0:
		# a set-up gun stays laid on its arc; told to face well away, the team shifts it round
		if squad.facing != Vector2.ZERO and absf(wrapf(squad.facing.angle() - deploy_dir, -PI, PI)) > ARC:
			deploy_dir = squad.facing.angle()
			setup_t = minf(setup_t, 0.5)
		facing = lerp_angle(facing, deploy_dir, minf(1.0, dt * 3.0))
	elif not moving and burst_left == 0 and flash <= 0.0 and squad.facing != Vector2.ZERO:
		facing = lerp_angle(facing, squad.facing.angle(), minf(1.0, dt * 3.0))
	var under_fire := now - last_hit_time < 3.0
	# caught in a crossfire, nowhere feels safe: fear fades slower and nerves fray faster
	var crossfire: bool = under_fire and not data.get("steadfast", false) and not main.no_flank and squad.in_crossfire(now)
	suppression = maxf(0.0, suppression - dt * (4.0 if under_fire else 12.0) * (0.85 if crossfire else 1.0))
	if not under_fire:
		# men who broke and got clear of the fire pull themselves together quickly
		var regain := 1.2 + 2.0 * squad.leader_bonus(self) + (2.0 if state == State.ROUTING else 0.0)
		morale = minf(max_morale, morale + dt * regain)
	elif suppression > 50.0:
		morale -= dt * (suppression - 50.0) * 0.03 * nerve * (1.1 if crossfire else 1.0)
	_update_state(under_fire)
	match state:
		State.ROUTING:
			_follow_path(dt, true)
		State.PINNED:
			# pinned men with orders crawl after the squad, unless the fire is too heavy
			if path_i < path.size() and (suppression < 85.0 or on_hot_ground()):
				_follow_path(dt, false)
			else:
				moving = false
		State.READY:
			_follow_path(dt, false)
	if state != State.ROUTING and is_alive():
		if not _melee(dt, now):
			_fight(dt, now)
	else:
		in_melee = false
		melee_target = null
		charging = null
	if heavy:
		_update_setup(dt)
	if mortar:
		# the base plate goes down and the tube is laid once he stops (about 10 s with a loader by
		# him, longer alone); told to move, he packs it up first (see _follow_path)
		if state == State.ROUTING or in_melee:
			mortar_set = 0.0
		elif not moving and path_i >= path.size():
			var helper := squad.members.any(func(o): return o != self and o.is_alive() and o.data.get("mortar_loader", false) and o.position.distance_to(position) < 40.0)
			mortar_set = minf(1.0, mortar_set + dt / (MORTAR_SETUP if helper else MORTAR_SETUP * 1.5))
	_update_posture(dt)
	if burn > 0.0:
		_tick_burn(dt)
		if not is_alive():
			return
	if bleeding > 0.0:
		bleeding -= dt
		bleed_step -= dt
		if moving and bleed_step <= 0.0:
			bleed_step = 0.5
			main.decals.add_smear(position, -Vector2.from_angle(facing), 9.0, Color(colors.blood))
	if sword:
		sword.tick(dt, now)
	refresh_look()


var _look := 0
const LOD_ZOOM := 0.9  # zoomed further out than this, soldiers are drawn simply (the detail can't be seen)


## Redraw only when something about how he looks has changed (he's moved by his node's
## position, which needs no redraw): drawing every man every frame was the main cost.
func refresh_look() -> void:
	if not visible:
		return
	# turning shows in 5-degree steps and the stride at about 7 frames a second: plenty at this
	# size, and far fewer redraws when a whole army is on the move
	var crawl := crawl_level()
	if crawl > 0 and not _in_view():
		crawl = 0  # the bent picture can't be seen: don't redraw for each step
	if crawl > 0:
		crawl += Crawl.step_at(Crawl.build_for(self), walk) * 10
	var rising := int(rise_t * 20.0) if rise_t < 1.0 and _in_view() else -1
	var k := hash([crawl, rising, drawn_posture(), sword.look() if sword else 0, int(facing * 12.0), posture, int(lean * 4.0), squad.selected, squad.sub.has(self), state, ceili(hp * 8.0),
			flash > 0.0, int(swing * 4.0), int(walk * 0.6) if moving else -1, int(setup_t * 4.0) + int(mortar_set * 4.0) * 7, in_melee,
			charging != null, squad.prone, reload_t > 0.0, main.camera.zoom.x < LOD_ZOOM, main.paused and team == main.player_team])
	if k != _look or main.always_draw:
		_look = k
		queue_redraw()


## On screen, and near enough for the detail to be drawn?
func _in_view() -> bool:
	if main.camera.zoom.x < LOD_ZOOM:
		return false
	var d: Vector2 = (position - main.camera.position).abs()
	var half: Vector2 = get_viewport_rect().size * 0.5 / main.camera.zoom.x
	return d.x < half.x + 80.0 and d.y < half.y + 80.0


func _try_board() -> void:
	var v = board_vehicle
	if not is_instance_valid(v) or not v.is_alive() or v.free_space() <= 0:
		board_vehicle = null
		return
	if v.hull_gap(position) < radius + 8.0 or (v.is_giant and path_i >= path.size() and v.near_boarding(position)):
		v.take_aboard(self)
	elif path_i >= path.size() or not v.near_boarding(path[path.size() - 1]):
		path = map.find_path(position, v.position)
		path_i = 0
		running = true


## How he holds himself: flat when pinned or in the Down stance (but kneeling behind
## waist-high cover, so he can see over it), kneeling when in cover or a trench, otherwise upright.
## When firing from behind a wall or wreck he leans out round it.
func _update_posture(dt: float) -> void:
	var was := posture
	in_trench = map.get_t(map.cell_of(position)) == BattleMap.T.TRENCH
	if in_trench:
		posture = "stand" if moving or charging != null or (in_melee and state != State.PINNED) else "crouch"  # down behind the lip of it, whatever his stance
	elif state == State.PINNED:
		posture = "prone"
	elif in_melee or charging != null:
		posture = "stand"
	elif heavy and setup_t > 0.0:
		posture = "prone" if squad.prone else "crouch"
	elif squad.prone and not (running and moving):
		posture = "crouch" if behind_low else "prone"
	elif (in_cover or behind_low) and not moving:
		posture = "crouch"
	else:
		posture = "stand"
	if posture_lock != "":
		posture = posture_lock
	# he eases into the crawl and back out of it (quickly, if he's getting up)
	if posture == "prone":
		crawl_t = move_toward(crawl_t, 1.0 if moving else 0.0, dt * 2.2)
	else:
		crawl_t = move_toward(crawl_t, 0.0, dt * 8.0)
	_update_rise(was, dt)
	var firing := burst_left > 0 or flash > 0.0
	var want := 0.0
	peek_t = maxf(0.0, peek_t - dt)
	if peek_t > 0.0 and not moving and state != State.ROUTING:
		want = lean_side
	elif firing and corner_cover and not moving:
		if lean == 0.0:
			# lean towards whichever side is open
			var side := Vector2.from_angle(facing).orthogonal()
			var right_open := not map.blocks(map.get_t(map.cell_of(position + side * BattleMap.CELL)))
			lean_side = 1.0 if right_open else -1.0
		want = lean_side
	lean = move_toward(lean, want, dt * 6.0)


## Is there something to rest a heavy gun on here: the team lying Down, a window, low
## cover or rubble just in front, or the lip of a crater, trench or rubble heap he's in?
func can_brace() -> bool:
	if squad.prone:
		return true
	var own := map.get_t(map.cell_of(position))
	if own == BattleMap.T.CRATER or own == BattleMap.T.RUBBLE or own == BattleMap.T.TRENCH:
		return true
	for off in [0.0, -0.8, 0.8]:
		var t := map.get_t(map.cell_of(position + Vector2.from_angle(facing + off) * BattleMap.CELL))
		if t == BattleMap.T.LOW or t == BattleMap.T.WINDOW or t == BattleMap.T.RUBBLE or t == BattleMap.T.WRECK \
				or t == BattleMap.T.WALL:
			return true
	return false


## His loader, if he's beside the gun and free to work it.
func loader_at_hand() -> Soldier:
	for m in squad.members:
		if m != self and m.data.get("loader", false) and not m.heavy and m.state == State.READY and not m.in_melee \
				and m.position.distance_to(position) < 40.0:
			return m
	return null


func is_reloading() -> bool:
	return heavy and reload_t > 0.0


func is_set_up() -> bool:
	return heavy and setup_t >= 1.0


## Heavy guns: set up over a couple of seconds when he's stopped somewhere he can brace
## it (slower without his loader); packed up the moment he moves.
func _update_setup(dt: float) -> void:
	if moving or state == State.ROUTING or in_melee:
		setup_t = 0.0
		return
	if not can_brace():
		setup_t = maxf(0.0, setup_t - dt)
		return
	if setup_t <= 0.0:
		deploy_dir = facing
	var helped := loader_at_hand() != null
	setup_t = minf(1.0, setup_t + dt / (SETUP_TIME * (1.0 if helped else 1.6)))


func _update_state(under_fire: bool) -> void:
	if state == State.ROUTING:
		if morale > 40.0 and not under_fire:
			state = State.READY  # rallied: he stops running and can be ordered back in
			halt()
		return
	if morale < 12.0:
		_start_rout()
		return
	if state == State.PINNED:
		if suppression < 30.0 and morale > 30.0:
			state = State.READY
	elif suppression > 70.0 or morale < 22.0:
		state = State.PINNED


func _start_rout() -> void:
	state = State.ROUTING
	burst_left = 0
	running = true
	var edge_x := 4.0 if team == 0 else BattleMap.W * BattleMap.CELL - 4.0
	path = map.find_path(position, Vector2(edge_x, position.y))
	path_i = 0


## A mortar crew told to move first packs the mortar up (about as long as setting it up),
## and only then sets off. (Running away, they leave it standing and go.)
const MORTAR_SETUP := 10.0
const MORTAR_PACK := 10.0


## How near a man must come to a point on his way (not the last) before he heads for the next.
const CORNER := 14.0


func _restart_progress() -> void:
	stall = 0.0
	want_step = 0.0
	progress_from = position


func _follow_path(dt: float, fleeing: bool) -> void:
	var scorched := on_hot_ground()
	if scorched:
		mortar_set = 0.0  # no time to pack it up: he grabs it and goes
	if mortar and not fleeing and mortar_set > 0.0 and path_i < path.size():
		moving = false
		mortar_set = maxf(0.0, mortar_set - dt / MORTAR_PACK)
		if swing <= 0.0 and randf() < dt * 0.8:
			swing = 1.0  # working the base plate loose
		return
	if path_i >= path.size():
		moving = false
		_restart_progress()
		if fleeing:
			state = State.FLED
			visible = false
			main.on_fled(self)
		return
	if in_melee and not fleeing and not scorched and not (running and squad.running):
		moving = false  # locked in a fight: he can't just walk off
		return
	if wait_for_squad and not fleeing and not scorched:
		moving = false
		_restart_progress()
		return
	# near enough to a corner and the way to the next point is open: go on to that. (Needing to
	# stand on the exact spot made whole squads jam, each man shoving the others off it.)
	if path_i < path.size() - 1 and position.distance_squared_to(path[path_i]) < CORNER * CORNER \
			and map.clear_walk(position, path[path_i + 1]):
		path_i += 1
	var target := path[path_i]
	var to := target - position
	var spd := speed * map.speed_mult(position) * map.slope_mult(position, to.normalized())
	if scorched:
		spd *= 1.7  # nobody walks, or crawls, across molten ground
	elif state == State.PINNED:
		spd *= 0.25 if not in_trench else 0.45  # crawling under fire (stooping, in a trench)
	elif squad.prone and not fleeing:
		spd *= 0.35 if not in_trench else 0.6  # crawling (or stooping along a trench)
	elif running:
		spd *= 1.7
	if suppression > 40.0 and not scorched:
		spd *= 0.6
	if rise_t < 1.0 and not scorched:
		spd *= lerpf(0.2, 1.0, rise_t * rise_t)  # still getting to his feet
	var step := spd * dt
	var dist := to.length()
	if dist <= step:
		position = target
		path_i += 1
	else:
		position += to / dist * step
	if dist > 0.5 and burst_left == 0:
		facing = lerp_angle(facing, to.angle(), minf(1.0, dt * 8.0))
	moving = true
	walk += dt * spd * 0.25
	# held up (by men standing in the way)? Measured over a moment, not frame by frame: the
	# spacing check only runs every other frame, so a man being shoved back still moves on the rest
	squeeze = maxf(0.0, squeeze - dt)
	stall += dt
	want_step += step
	if stall >= 0.7:
		if position.distance_to(progress_from) < want_step * 0.35:
			squeeze = 1.2  # squeeze past them
			stalls += 1
			if stalls >= 4 and not fleeing and path_i < path.size():
				stalls = 0
				path = map.find_path(position, path[path.size() - 1])  # still stuck: look for another way
				path_i = 0
		else:
			stalls = 0
		_restart_progress()


func _fight(dt: float, now: float) -> void:
	if mortar:
		return  # the mortar is fired by the squad as a battery (see Mortars)
	cooldown -= dt
	if burst_left > 0:
		burst_timer -= dt
		if burst_timer <= 0.0:
			if is_instance_valid(burst_target) and burst_target.is_alive():
				facing = (burst_target.position - position).angle()
				flash = 0.06
				last_fire_time = now
				main.resolve_shot(self, burst_target, weapon, muzzle_pos())
			burst_left -= 1
			burst_timer = weapon.gap
		return
	if cooldown > 0.0:
		return
	var bp = breach_point() if can_breach() else null
	if bp != null:
		if position.distance_to(bp) <= weapon.range and map.los_clear(position, bp):
			facing = (bp - position).angle()
			flash = 0.08
			last_fire_time = now
			main.resolve_point_shot(self, bp, weapon, muzzle_pos())
			cooldown = weapon.cooldown * randf_range(0.9, 1.15) * (2.5 if state == State.PINNED else 1.0)
			return
	if heavy and moving:
		return  # can't fire a heavy gun on the move
	if heavy and reload_t > 0.0:
		# the loader changes the ammunition; on his own the gunner takes far longer
		var l := loader_at_hand()
		reload_t -= dt * (1.0 if l != null else RELOAD / RELOAD_ALONE)
		if l != null:
			l.facing = (position - l.position).angle()
			if l.swing <= 0.0 and randf() < dt * 1.5:
				l.swing = 1.0  # heaving the new belt / power cell into place
		if reload_t <= 0.0:
			ammo = MAG
		return
	var t := pick_target(weapon, position)
	if t == null and not moving and state == State.READY and not heavy and _squad_engaged(now):
		# a wall in the way while his mates are fighting: lean out round it to either side
		var side := Vector2.from_angle(facing).orthogonal()
		for sgn in ([1.0, -1.0] if randf() < 0.5 else [-1.0, 1.0]):
			var lp: Vector2 = position + side * sgn * radius * 1.5
			if map.blocks(map.get_t(map.cell_of(lp))):
				continue
			t = pick_target(weapon, lp)
			if t != null:
				lean_side = sgn
				main.peeks[team] += 1
				peek_t = float(weapon.burst) * float(weapon.gap) + 1.2  # stays out for the burst
				break
	if t == null:
		cooldown = randf_range(0.3, 0.6)
		return
	if is_set_up() and absf(wrapf((t.position - position).angle() - deploy_dir, -PI, PI)) > ARC:
		setup_t = 0.5  # outside its arc: shift the gun round first
		deploy_dir = (t.position - position).angle()
		facing = deploy_dir
		cooldown = 0.4
		return
	burst_target = t
	burst_left = weapon.burst
	burst_timer = 0.0
	var cd: float = weapon.cooldown * randf_range(0.85, 1.2)
	if state == State.PINNED:
		cd *= 2.5
	cooldown = cd
	if heavy:
		ammo -= 1
		if ammo <= 0:
			reload_t = RELOAD  # that load's spent: change the ammunition


## Riding in something with firing ports: he shoots out of his at whatever is within `half` of the
## way it looks (mid), braced on its sill. (Mortars and flamers can't be used from in there.)
func fight_from_port(dt: float, now: float, mid: float, half: float) -> void:
	flash = maxf(0.0, flash - dt)
	suppression = maxf(0.0, suppression - dt * 12.0)
	posture = "stand"
	moving = false
	if mortar or weapon.get("flame", false):
		return
	if heavy:
		setup_t = 1.0
		deploy_dir = mid
	cooldown -= dt
	if burst_left > 0:
		burst_timer -= dt
		if burst_timer <= 0.0:
			burst_left -= 1
			burst_timer = weapon.gap
			if is_instance_valid(burst_target) and burst_target.is_alive():
				facing = (burst_target.position - position).angle()
				flash = 0.06
				last_fire_time = now
				main.resolve_shot(self, burst_target, weapon, position + Vector2.from_angle(facing) * 5.0)
		return
	if cooldown > 0.0:
		return
	squad.focus = carrier.squad.focus
	burst_target = pick_target(weapon, position, mid, half)
	if burst_target == null:
		facing = mid
		cooldown = randf_range(0.3, 0.6)
		return
	burst_left = weapon.burst
	burst_timer = 0.0
	cooldown = float(weapon.cooldown) * randf_range(0.85, 1.2)
	if heavy:
		ammo -= 1
		if ammo <= 0:
			ammo = MAG
			cooldown += RELOAD


# ---------------------------------------------------------------- close combat

## Pinned, or lying flat in the Down stance: easy meat for a man with a blade.
func grounded() -> bool:
	return state == State.PINNED or (squad.prone and not in_trench)


## In a trench, how much of a blow someone at `from` lands from behind him: 0 from the front or
## sides (or when he's not in a trench), up to 1 from straight behind and close in.
func trench_rear(from: Vector2) -> float:
	if not in_trench:
		return 0.0
	var off := absf(wrapf((from - position).angle() - facing, -PI, PI))
	return smoothstep(deg_to_rad(100.0), deg_to_rad(140.0), off) * lerpf(1.0, 0.35, clampf((position.distance_to(from) - 70.0) / 180.0, 0.0, 1.0))


func _reach(e: Soldier) -> float:
	return radius + e.radius + 6.0


## A foot soldier of the other side at arm's length, nearest first.
func _foe_in_reach() -> Soldier:
	var best: Soldier = null
	var bd := INF
	for e in main.soldiers:
		if e.team == team or e.is_vehicle or not e.is_alive() or e.state == State.EMBARKED:
			continue
		var d := position.distance_to(e.position) - _reach(e)
		if d <= 0.0 and d < bd:
			bd = d
			best = e
	return best


## An enemy close enough for assault troops to rush, with a short way to him.
func _charge_target() -> Soldier:
	if squad.prone or state != State.READY or board_vehicle != null:
		return null  # in the Down stance they hold back
	var best: Soldier = null
	var bd := CHARGE_RANGE
	for e in main.soldiers:
		if e.team == team or e.is_vehicle or not e.is_alive() or e.state == State.EMBARKED \
				or e.state == State.ROUTING or not e.seen_by[team]:
			continue
		var d := position.distance_to(e.position) - (35.0 if e.grounded() else 0.0)  # men on the ground draw them in
		if d < bd and map.los_clear(position, e.position):
			bd = d
			best = e
	return best


## Close combat. Returns true while he's fighting or rushing in (and so not shooting).
func _melee(dt: float, now: float) -> bool:
	if is_vehicle:
		return false
	melee_cd -= dt
	swing = maxf(0.0, swing - dt * 4.0)
	var foe := _foe_in_reach()
	if foe == null and charger:
		charge_check -= dt
		if charging != null and (not is_instance_valid(charging) or not charging.is_alive() \
				or charging.state == State.ROUTING or position.distance_to(charging.position) > CHARGE_RANGE * 1.4):
			charging = null
		if charge_check <= 0.0:
			charge_check = 0.35
			var t := charging if charging != null else _charge_target()
			if t != null:
				var p := map.find_path(position, t.position)
				var plen := 0.0
				var prev := position
				for q in p:
					plen += prev.distance_to(q)
					prev = q
				if p.size() > 0 and plen < position.distance_to(t.position) * 1.6 + 24.0:
					if charging == null:
						charge_fresh = true
						if path_i < path.size():
							resume_to = path[path.size() - 1]
					charging = t
					path = p
					path_i = 0
					running = true
				elif charging == t:
					charging = null
		if charging != null:
			in_melee = false
			burst_left = 0
			return true
	if foe == null:
		in_melee = false
		melee_target = null
		if charging == null and resume_to != null:
			go_to(resume_to, squad.running)  # the fight's over: back to what he was doing
			resume_to = null
		elif charging == null and running and path_i >= path.size():
			running = squad.running
		return false
	if not in_melee and charging != null:
		# crashing into the enemy line: a shock to them
		foe.add_suppression(25.0 if foe.grounded() else 15.0, now)
		halt()
	in_melee = true
	charging = null
	melee_target = foe
	burst_left = 0
	facing = lerp_angle(facing, (foe.position - position).angle(), minf(1.0, dt * 12.0))
	if melee_cd <= 0.0:
		_strike(foe, now)
	return true


func _strike(foe: Soldier, now: float) -> void:
	var m := melee
	var p: float = m.hit
	var sees_it := absf(wrapf((position - foe.position).angle() - foe.facing, -PI, PI)) < 1.6
	if foe.grounded():
		# pinned or lying flat: he can't fend anything off, and assault troops butcher him
		p *= 1.5 if charger else 1.25
		if m.blade and int(m.dmg) >= 2:
			m = m.duplicate()
			m.dmg = int(m.dmg) + 1  # a heavy blade finishes a man on the ground
	elif foe.state == State.READY and sees_it:
		p *= 1.0 - float(foe.melee.parry)  # he sees it coming and fends it off
	elif not sees_it:
		p *= 1.25  # struck from behind
	if charge_fresh:
		p *= 1.3
		charge_fresh = false
	if grounded():
		p *= 0.5  # fighting back from the ground
	var rear := foe.trench_rear(position)
	if rear > 0.0:
		m = m.duplicate()
		m.dmg = float(m.dmg) * (1.0 + 0.5 * rear)  # dropping in on him from behind
	p = minf(p, 0.95)
	swing = 1.0
	if sword:
		sword.strike()
	melee_cd = float(m.cooldown) * randf_range(0.85, 1.15) * (1.8 if grounded() else 1.0)
	last_fire_time = now
	foe.add_suppression(6.0, now)
	main.resolve_blow(self, foe, m, randf() < p)


## Is his squad in a fight (someone fired or was shot at in the last few seconds)?
func _squad_engaged(now: float) -> bool:
	for m in squad.members:
		if m.is_alive() and (now - m.last_fire_time < 3.0 or now - m.last_hit_time < 3.0):
			return true
	return false


func can_breach() -> bool:
	return weapon.get("blast", 0.0) > 0.0


## The wall this soldier's squad was told to shell, if it's still standing.
func breach_point():
	if squad.fire_point == null:
		return null
	var fp: Vector2 = squad.fire_point
	if map.get_t(map.cell_of(fp)) != BattleMap.T.WALL:
		squad.fire_point = null  # it's down
		return null
	return fp


## Whether weapon w could ever damage this unit (infantry: always; vehicles override).
func hurt_by(_w: Dictionary) -> bool:
	return true


func _can_hit(e: Soldier, w: Dictionary, from: Vector2) -> bool:
	return e.is_alive() and e.seen_by[team] and e.hurt_by(w) \
			and from.distance_to(e.aim_point(from) if e.is_giant else e.position) <= w.range and map.los_clear(from, e.aim_point(from))


## Best enemy for weapon w fired from `from`: the squad's ordered target if possible,
## otherwise the closest, with anti-tank weapons preferring vehicles. A gun that only covers
## part of the way round takes nothing further than `half` from the heading `mid`.
func pick_target(w: Dictionary, from: Vector2, mid := 0.0, half := TAU) -> Soldier:
	var focus: Soldier = squad.focus
	if focus != null and is_instance_valid(focus) and _can_hit(focus, w, from) \
			and absf(angle_difference(mid, (focus.position - from).angle())) <= half:
		return focus
	var anti_tank: bool = w.get("pen", 0) >= 6
	var cands: Array = []
	for e in main.soldiers:
		if e.team == team or not e.is_alive() or not e.seen_by[team] or not e.hurt_by(w):
			continue
		if e.in_melee and is_instance_valid(e.melee_target) and e.melee_target.team == team:
			continue  # he's grappling with one of ours: no clear shot
		var d := from.distance_to(e.aim_point(from) if e.is_giant else e.position)
		if d > w.range or absf(angle_difference(mid, (e.position - from).angle())) > half:
			continue
		var score := d + (250.0 if e.state == State.ROUTING else 0.0)
		if squad.facing != Vector2.ZERO and absf(wrapf((e.position - from).angle() - squad.facing.angle(), -PI, PI)) > 1.3:
			score += 140.0  # prefer targets in the arc the squad is watching
		if heavy and is_set_up() and absf(wrapf((e.position - from).angle() - deploy_dir, -PI, PI)) > ARC:
			score += 600.0  # a set-up gun keeps to its arc while there's anything in it
		if e.is_vehicle:
			score += -400.0 if anti_tank else 150.0
		cands.append([score, e])
	cands.sort_custom(func(a, b): return a[0] < b[0])
	for c in cands:
		if map.los_clear(from, c[1].aim_point(from)):
			return c[1]
	return null


func add_suppression(v: float, now: float) -> void:
	suppression = minf(100.0, suppression + v * nerve)
	morale -= v * 0.05 * nerve
	last_hit_time = now


## dmg is in wounds, and may be a fraction of one.
func take_hit(dmg: float, from: Soldier) -> void:
	_lose(dmg, from)
	if is_alive():
		morale -= 10.0 * nerve
		bleeding = 6.0  # a wounded man leaves a trail for a while
		if faction == "legion":
			main.sfx.play("legion_hurt", position, 0.0, 0.06)  # a yelp or a grunt as he's hit


func _lose(dmg: float, from: Soldier) -> void:
	main.record.harm(self, minf(dmg, hp), from)
	hp -= dmg
	if hp < 0.001:  # (fractions don't always add up to exactly nothing)
		hp = 0.0
		state = State.DEAD
		z_index = -1
		burst_left = 0
		moving = false
		main.record.killed(self, from)
		main.on_death(self, from)
		queue_redraw()


var burn := 0.0                # wounds still to come from the fire on him
var burn_from: Soldier = null  # who set him alight (null: the ground, or a burning bush)
var burn_strike := -1          # the side whose bombardment's molten ground did, or -1
var flames: SimpleParticles = null


## Set him alight, or feed the fire already on him: `dose` wounds more, over the next few seconds.
func set_alight(dose: float, from: Soldier, strike := -1) -> void:
	if not is_alive() or is_vehicle or dose <= 0.0:
		return
	if burn <= 0.0 and faction == "legion":
		main.sfx.play("legion_hurt", position, 0.0, 0.06)
	burn += dose
	burn_from = from
	burn_strike = strike
	main.show_flames(self)


## Burnt, by a jet of flame or the ground he stands on: his nerve suffers by how much it hurts,
## without the shock of being shot.
func scorch(dmg: float, from: Soldier) -> void:
	morale -= 10.0 * dmg * nerve
	_lose(dmg, from)


func douse() -> void:
	burn = 0.0
	if flames != null:
		flames.emitting = false


func _tick_burn(dt: float) -> void:
	var lost := minf(burn, maxf(burn * GameData.BURN_SHARE, GameData.BURN_LEAST) * dt)
	morale -= (10.0 * lost + 0.5 * dt) * nerve
	burn -= lost
	burn_lost += lost
	if burn < 0.0005:
		douse()
	main.record.strike = burn_strike
	_lose(lost, burn_from)
	main.record.strike = -1
	if not is_alive():
		if burn_strike >= 0:
			main.support.count_burnt(burn_strike)
		main.burn_deaths += 1
		douse()


static var burn_lost := 0.0  # test aid: wounds taken from burning, all told


# ---------------------------------------------------------------- drawing

func _draw() -> void:
	var t0 := Time.get_ticks_usec()
	_draw_body()
	var us := Time.get_ticks_usec() - t0
	main.draw_us += us
	main.draw_n += 1
	main.draw_hud_us += us
	main.draw_hud_n += 1


func _draw_body() -> void:
	var outlined := TroopOutline.shows(self)
	if outline:
		outline.visible = outlined  # (placed below)
	if gun_outline and not outlined:
		gun_outline.visible = false
	if state == State.DEAD:
		if sun_shadow:
			sun_shadow.place("", Rect2(), Vector2.ZERO, 0.0)  # lying flat: no shadow to speak of
		if gun_shadow:
			gun_shadow.place("", Rect2(), Vector2.ZERO, 0.0)
		_draw_corpse()
		return
	if outlined:
		if outline == null:  # no baked picture to outline: a ring instead
			draw_arc(Vector2.ZERO, radius + 4.0, 0, TAU, 24, TroopOutline.color_for(self), 1.5)
	elif squad.selected:
		draw_arc(Vector2.ZERO, radius + 5.0, 0, TAU, 28, Color(0.45, 1.0, 0.45, 0.85), 1.5)
	elif team == main.player_team and not main.autotest_hide_outline:
		# a faint ring round your own men so they stand out from the ground (stronger while paused)
		draw_arc(Vector2.ZERO, radius + 3.5, 0, TAU, 24, Color(1.0, 0.97, 0.88, 0.5 if main.paused else 0.22), 1.6 if main.paused else 1.2)
	var prone := drawn_posture() == "prone"
	var crouch := drawn_posture() == "crouch" or drawn_posture() == "rise"
	var r := radius
	var off := lean_offset()  # leaning out round cover
	var leg: Color = Color(RAIDER_COAT if kind.begins_with("raider") else colors.coat).darkened(0.18)
	if faction == "sworn" and body_sprite() != null:
		leg = Color(colors.armour).darkened(0.15)  # armoured legs, the dark red of the plate
	# shadow: long and low when lying flat, small when kneeling
	if prone:
		var long := 1.0 - gather() if is_rising() else 1.0  # (shorter as he gathers himself up)
		draw_set_transform(off + Vector2(2, 3) - Vector2.from_angle(facing) * r * 0.6 * long, facing, Vector2(lerpf(1.0, 1.9, long), 0.8))
	else:
		draw_set_transform(Vector2(3, 4), 0, Vector2(0.85, 0.7) if crouch else Vector2(1, 0.8))
	if not (outlined and outline):  # (it would dim one side of the outline)
		draw_circle(Vector2.ZERO, r + 1.0, Color(0, 0, 0, 0.35))  # stays where he stands: leaning out, his body pulls away from it
	if absf(lean) > 0.05:
		# leaning out round cover: his body stretched from where he stands to where he looks out
		draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
		draw_line(Vector2.ZERO, off, Color(Color(colors.coat).darkened(0.2), 0.6), r * 1.1)
		draw_circle(Vector2.ZERO, r * 0.55, Color(Color(colors.coat).darkened(0.25), 0.6))
	# a blow twists his body into it: a slash with a blade, a jab with a gun butt
	var twist: float = sword.pose[4] if swings_arm() else sin(swing * PI) * (0.45 if melee.get("blade", false) else 0.8)
	var fa := facing + twist + lean * 0.35  # leaning out: the body twists round the corner
	draw_set_transform(off, fa, Vector2.ONE)
	var bscale := Vector2.ONE
	if prone:
		# legs stretched out behind him, shuffling when he crawls
		var c := sin(walk * 1.5) * r * 0.25 if moving else 0.0  # (zoomed out, or no picture)
		var own: bool = prone_sprite() and main.camera.zoom.x >= LOD_ZOOM
		for sgn in ([] if own else [-1.0, 1.0]):  # (his own lying-down image has its legs baked in)
			var k: float = c * sgn
			draw_line(Vector2(-r * 0.6, sgn * r * 0.3), Vector2(-r * 1.9 + k, sgn * r * 0.42), Color(0, 0, 0, 0.35), r * 0.62)
			draw_line(Vector2(-r * 0.6, sgn * r * 0.3), Vector2(-r * 1.85 + k, sgn * r * 0.4), leg, r * 0.5)
			if faction == "sworn":  # knee plate and a light along the greave
				draw_circle(Vector2(-r * 1.15 + k * 0.5, sgn * r * 0.35), r * 0.22, Color(0.17, 0.16, 0.16))
				draw_line(Vector2(-r * 1.3 + k * 0.5, sgn * r * 0.33), Vector2(-r * 1.75 + k, sgn * r * 0.37), leg.lightened(0.1), r * 0.1)
			draw_circle(Vector2(-r * 1.95 + k, sgn * r * 0.4), r * 0.26, Color(0.12, 0.11, 0.1))  # boots
		bscale = Vector2.ONE if own else Vector2(1.1, 0.82)
		draw_set_transform(off, fa, bscale)
	elif main.camera.zoom.x >= LOD_ZOOM and body_sprite() != null and kneel_sprite():
		pass  # his own kneeling image has its legs baked in
	elif crouch:
		# kneeling: one knee forward, the other foot tucked behind
		draw_circle(Vector2(r * 0.55, -r * 0.55), r * 0.36, leg if faction != "sworn" else Color(0.17, 0.16, 0.16))  # knee forward (a steel knee plate on the Sworn)
		draw_line(Vector2(-r * 0.2, r * 0.45), Vector2(-r * 0.95, r * 0.5), leg.darkened(0.15), r * 0.42)
		draw_circle(Vector2(-r * 1.05, r * 0.5), r * 0.24, Color(0.12, 0.11, 0.1))  # foot tucked behind
		draw_set_transform(off, fa, Vector2(0.86, 0.9))
		bscale = Vector2(0.86, 0.9)
	elif moving:
		var sw := sin(walk) * r * 0.45
		draw_circle(Vector2(sw, -r * 0.38), r * 0.32, leg)
		draw_circle(Vector2(-sw, r * 0.38), r * 0.32, leg)
	var bs := body_sprite() if main.camera.zoom.x >= LOD_ZOOM else null
	set_meta("body_tf", Transform2D(fa, bscale, 0.0, off))
	if outlined and outline:
		_place_outline(off, fa, bscale)
	if main.camera.zoom.x < LOD_ZOOM:
		_draw_simple()
	elif bs != null:
		_draw_sprite_body(bs)
		if sun_shadow:
			var hs := SHADOW_HEIGHT * ((1.0 if prone_sprite() else 0.3) if prone else 0.65 if crouch and not kneel_sprite() else 1.0)
			sun_shadow.place(body_sprite_name(), sprite_rect(bs, prone_sprite()), off, fa, bscale, hs, _crawl_mesh(Crawl.Layer.HEIGHT))
		if gun_shadow:
			if heavy and setup_t > 0.0:
				gun_shadow.place("hwgun_" + gunner_kind(), gun_rect(), off, fa, Vector2.ONE, SHADOW_HEIGHT * 0.8)
			elif mortar and mortar_set >= 0.5 and sprite_tex("mortar_tube") != null:
				var mt := sprite_tex("mortar_tube")
				gun_shadow.place("mortar_tube", sprite_rect(mt), off, fa, Vector2.ONE, SHADOW_HEIGHT * 0.8)
			else:
				gun_shadow.place("", Rect2(), Vector2.ZERO, 0.0)
	elif faction == "sworn":
		_draw_sworn()
	else:
		_draw_conscript()
	if sun_shadow and bs == null:
		sun_shadow.place("", Rect2(), Vector2.ZERO, 0.0)
		if gun_shadow:
			gun_shadow.place("", Rect2(), Vector2.ZERO, 0.0)
	if mortar:
		_draw_mortar(r)
	if flash > 0.0 and not mortar:
		var m := Vector2(radius + 10.0, 3.0)
		var pts := PackedVector2Array()
		for i in 8:
			var rr := 6.0 if i % 2 == 0 else 2.5
			pts.append(m + Vector2.from_angle(i * TAU / 8.0) * rr)
		draw_colored_polygon(pts, Color(1.0, 0.9, 0.5, 0.95))
	draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	if squad.prone and squad.selected:
		draw_line(Vector2(-4, r + 7.0), Vector2(4, r + 7.0), Color(0.6, 0.8, 1.0, 0.8), 1.5)  # Down stance marker
	if hp < max_hp or (max_hp > 1.0 and squad.selected):
		# a pip a wound, part filled for part of one (a man with only one has a longer pip)
		var pips := ceili(max_hp)
		var w := 4.0 if pips > 1 else 8.0
		for i in pips:
			var at := Vector2(-pips * (w + 1.0) * 0.5 + i * (w + 1.0), radius + 4.0)
			var full := clampf(hp - i, 0.0, 1.0)
			if full < 1.0:
				draw_rect(Rect2(at, Vector2(w, 2)), Color(0.2, 0.2, 0.2))
			if full > 0.0:
				draw_rect(Rect2(at, Vector2(maxf(w * full, 0.5), 2)), Color(0.9, 0.85, 0.6))
	if state == State.PINNED:
		draw_circle(Vector2(0, -radius - 6.0), 2.5, Color(1.0, 0.8, 0.2))
	elif state == State.ROUTING:
		draw_circle(Vector2(0, -radius - 6.0), 2.5, Color(1, 1, 1))


## The line round his picture, and round his heavy gun or mortar when that stands apart from him.
func _place_outline(off: Vector2, angle: float, scl: Vector2) -> void:
	var col := TroopOutline.color_for(self)
	outline.place(body_sprite_name(), sprite_rect(body_sprite(), prone_sprite()), col, off, angle, scl, _crawl_mesh(Crawl.Layer.HEIGHT))
	if gun_outline == null:
		return
	if heavy and setup_t > 0.0:
		gun_outline.place("hwgun_" + gunner_kind(), gun_rect(), col, off, angle)
	elif mortar and mortar_set >= 0.5 and sprite_tex("mortar_tube") != null:
		gun_outline.place("mortar_tube", sprite_rect(sprite_tex("mortar_tube")), col, off, angle)
	else:
		gun_outline.visible = false


## Where a set-up heavy gun's image is drawn.
func gun_rect() -> Rect2:
	return Rect2(Vector2(-2.3 * radius + deploy_gap(), -1.45 * radius), sprite_tex("hwgun_" + gunner_kind()).diffuse_texture.get_size() / SPRITE_PX)


## A Legion soldier from above: a long greatcoat with its skirts behind him, webbing and
## pouches, a pack and rolled blanket, sleeves and gloved hands on his weapon, and a steel
## helmet over a rebreather mask whose hose loops back to the pack. Sergeants wear a
## red sash and a gilded crest; raiders go without packs, in darker coats with bandoliers.
func _draw_conscript() -> void:
	var coat: Color = colors.coat
	var arm: Color = colors.armour
	var trim: Color = colors.trim
	var r := radius
	var ld := Vector2(-0.6, -0.8).rotated(-facing)
	var dark := Color(0.04, 0.04, 0.03, 0.9)
	var raider := kind.begins_with("raider")
	var stubber := kind == "gunner"
	if raider:
		coat = coat.darkened(0.3)  # raiders' coats are dyed dark for night work
	var leather := Color(0.3, 0.22, 0.14)
	var wood := Color(0.36, 0.24, 0.14)
	var gunmetal := Color(0.2, 0.2, 0.19)
	# the greatcoat's skirts, flaring out behind him
	var skirt := PackedVector2Array([Vector2(0, -r * 0.72), Vector2(-r * 0.9, -r * 0.85), Vector2(-r * 1.3, -r * 0.4),
			Vector2(-r * 1.35, r * 0.4), Vector2(-r * 0.9, r * 0.85), Vector2(0, r * 0.72)])
	draw_colored_polygon(skirt, coat.darkened(0.18))
	draw_line(Vector2(-r * 0.6, 0), Vector2(-r * 1.33, 0), coat.darkened(0.45), 0.6)  # the vent at the back
	# what he carries on his back
	if data.get("loader", false):
		_gun(Rect2(-r * 1.45, -r * 0.55, r * 0.75, r * 1.1), Color(0.3, 0.28, 0.18))  # crate of power cells
		for k in 3:
			draw_rect(Rect2(-r * 1.35 + k * r * 0.22, -r * 0.4, r * 0.14, r * 0.8), Color(1.0, 0.55, 0.25, 0.75))
	elif heavy:
		_gun(Rect2(-r * 1.3, -r * 0.5, r * 0.6, r), Color(0.26, 0.26, 0.2))  # the gun's power pack
		draw_circle(Vector2(-r, 0), r * 0.15, Color(1.0, 0.55, 0.25))
	elif not raider:
		_gun(Rect2(-r * 1.25, -r * 0.5, r * 0.6, r), arm.darkened(0.1))  # pack
		draw_colored_polygon(_ell(Vector2(-r * 1.3, 0), r * 0.24, r * 0.72, 12), Color(0.42, 0.38, 0.3))  # rolled blanket
		draw_line(Vector2(-r * 1.3, -r * 0.4), Vector2(-r * 1.3, r * 0.4), Color(0.25, 0.22, 0.17), 0.6)
	# the body in its coat, with webbing
	_plate(Vector2.ZERO, r * 0.66, r * 0.9, coat, ld, 0.8)
	draw_line(Vector2(-r * 0.45, -r * 0.55), Vector2(r * 0.4, -r * 0.55), leather, 0.9)  # shoulder straps
	draw_line(Vector2(-r * 0.45, r * 0.55), Vector2(r * 0.4, r * 0.55), leather, 0.9)
	for k in 3:  # ammunition pouches on his belt
		draw_rect(Rect2(r * 0.2 + k * 0.1, -r * 0.55 + k * r * 0.5, r * 0.28, r * 0.24), leather.darkened(0.15))
	if raider:
		draw_line(Vector2(-r * 0.45, -r * 0.7), Vector2(r * 0.45, r * 0.7), leather, 1.6)  # bandolier
		for k in 4:
			draw_circle(Vector2(-r * 0.45, -r * 0.7).lerp(Vector2(r * 0.45, r * 0.7), (k + 0.5) / 4.0), 0.6, Color(0.75, 0.6, 0.3))
	if is_leader and not raider:
		draw_line(Vector2(-r * 0.5, r * 0.65), Vector2(r * 0.4, -r * 0.7), Color(0.7, 0.12, 0.1), 1.6)  # sergeant's sash
	# arms: sleeves and gloved hands on the weapon
	var rear_hand := Vector2(r * 0.25, r * 0.38)
	var fore_hand := Vector2(r * 0.95, r * 0.32)
	if kind == "lancer":
		rear_hand = Vector2(r * 0.2, -r * 0.25)
		fore_hand = Vector2(r * 0.7, -r * 0.4)
	elif raider:
		fore_hand = Vector2(r * 0.35, -r * 0.7)  # the knife hand
	for pair in [[Vector2(0, r * 0.6), rear_hand], [Vector2(0, -r * 0.6), fore_hand]]:
		draw_line(pair[0], pair[1], dark, r * 0.36 + 1.2)
		draw_line(pair[0], pair[1], coat.lightened(0.05), r * 0.36)
		draw_circle(pair[1], r * 0.19, leather.darkened(0.2))  # glove
	# the weapon
	if heavy:
		_draw_heavy_gun(Color(0.42, 0.44, 0.36), Color(1.0, 0.55, 0.25), 5.5, r + 19.0)
	elif mortar:
		pass  # (the mortar is drawn on its own, see _draw_mortar)
	elif raider:
		_gun(Rect2(r * 0.1, r * 0.3, r + 3.0, 2.6), gunmetal)  # ripper gun, short and stubby
		draw_circle(Vector2(r * 0.65, r * 0.3 + 3.4), 2.0, Color(0.15, 0.13, 0.1))  # drum
		_draw_blade(fore_hand, r * (1.5 if kind == "raider_sgt" else 0.9), 1.4 if kind == "raider_sgt" else 1.1,
				Color(0.68, 0.68, 0.66), leather, kind == "raider_sgt")
	elif kind == "lancer":
		# the lance launcher over his shoulder: a long tube with a sight, the warhead poking out
		_gun(Rect2(-r * 1.1, -r * 0.62, r * 2.4, 4.0), Color(0.28, 0.3, 0.22))
		draw_rect(Rect2(r * 0.1, -r * 0.62 - 2.2, 2.2, 2.2), gunmetal)
		draw_colored_polygon(PackedVector2Array([Vector2(r * 1.3, -r * 0.62 - 1.0), Vector2(r * 1.3 + 5.0, -r * 0.62 + 2.0),
				Vector2(r * 1.3, -r * 0.62 + 5.0)]), Color(0.5, 0.38, 0.2))
	elif stubber:
		_gun(Rect2(r * 0.1, r * 0.2, r + 10.0, 3.2), gunmetal)  # heavy stubber
		_gun(Rect2(r * 0.3, r * 0.2 + 3.2, 3.5, 3.5), Color(0.34, 0.3, 0.17))  # ammo box
		draw_rect(Rect2(r + 9.0, r * 0.2 - 0.4, 2.0, 4.0), gunmetal.lightened(0.15))
	else:
		# lumen rifle: wooden stock and furniture, a dark barrel, a glowing power cell
		_gun(Rect2(-r * 0.15, r * 0.28, r * 0.6, 2.4), wood)
		_gun(Rect2(r * 0.4, r * 0.28 + 0.2, r + 4.5, 2.0), gunmetal)
		draw_rect(Rect2(r * 0.55, r * 0.28 + 2.2, 2.0, 1.6), Color(1.0, 0.55, 0.25, 0.9))  # power cell
	# the helmet: a steel dome with a brim, over the rebreather mask and goggles
	var hc := Vector2(r * 0.15, 0)
	var hr := r * 0.4
	draw_line(Vector2(r * 0.55, r * 0.15), Vector2(-r * 0.7, r * 0.35), Color(0.12, 0.12, 0.11), 1.1)  # rebreather hose to the pack
	draw_circle(hc, hr * 1.12, dark)
	draw_circle(hc, hr * 1.08, arm.darkened(0.15))  # the brim
	_plate(hc, hr * 0.86, hr * 0.86, arm, ld, 0.6, 14)
	draw_line(hc - Vector2(hr * 0.75, 0), hc + Vector2(hr * 0.5, 0), arm.lightened(0.18), 0.7)  # the comb along the top
	var mask := hc + Vector2(hr * 1.05, 0)
	draw_circle(mask, hr * 0.42, Color(0.18, 0.18, 0.17))  # the rebreather's snout
	draw_circle(mask + Vector2(hr * 0.15, 0), hr * 0.2, Color(0.08, 0.08, 0.08))
	for sgn in [-1.0, 1.0]:  # goggle lenses glinting under the brim
		draw_circle(hc + Vector2(hr * 0.75, sgn * hr * 0.45), hr * 0.2, Color(0.45, 0.5, 0.45))
		draw_circle(hc + Vector2(hr * 0.7, sgn * hr * 0.45 - 0.3), hr * 0.08, Color(0.85, 0.9, 0.8))
	if is_leader:
		draw_line(hc - Vector2(hr * 0.8, 0), hc + Vector2(hr * 0.6, 0), trim, 1.6)  # gilded crest


## Zoomed right out: a body, a head and a gun line in the side's colours.
func _draw_simple() -> void:
	var r := radius
	var coat: Color = RAIDER_COAT if kind.begins_with("raider") else colors.coat
	draw_circle(Vector2.ZERO, r * 0.85, Color(0.03, 0.03, 0.03))
	draw_circle(Vector2.ZERO, r * 0.75, coat)
	draw_line(Vector2(0, 2), Vector2(r + (14.0 if heavy else 7.0), 2), Color(0.1, 0.1, 0.1), 3.0 if heavy else 1.8)
	# (close combat troops keep their colours: the raiders' brown coats, the Oathblades' bone helms)
	draw_circle(Vector2(r * 0.15, 0), r * 0.42, OATHBLADE_BONE if kind in ["oathblade", "blade_champion"] else Color(colors.armour))
	if kind == "pyre_warden":
		draw_circle(Vector2(-r * 0.75, 0), r * 0.35, Color(0.88, 0.4, 0.08))  # his orange tanks
	if faction == "sworn":
		draw_circle(Vector2(r * 0.35, 0), r * 0.15, Color(1.0, 0.35, 0.15))


## An ellipse (optionally turned by rot) as a polygon.
func _ell(c: Vector2, rx: float, ry: float, n := 16, rot := 0.0) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in n:
		var a := i * TAU / n
		pts.append(c + Vector2(cos(a) * rx, sin(a) * ry).rotated(rot))
	return pts


## A piece of armour: its colour, a dark edge, and a lit crescent on the side the light
## comes from (ld, in the body's own frame), so it reads as a curved, polished plate.
func _plate(c: Vector2, rx: float, ry: float, col: Color, ld: Vector2, edge := 0.9, n := 16) -> void:
	var pts := _ell(c, rx, ry, n)
	draw_colored_polygon(pts, col)
	draw_colored_polygon(_ell(c + ld * minf(rx, ry) * 0.2, rx * 0.75, ry * 0.75, n), col.lightened(0.06))
	draw_colored_polygon(_ell(c + ld * minf(rx, ry) * 0.5, rx * 0.25, ry * 0.18, n), col.lightened(0.18))
	pts.append(pts[0])
	draw_polyline(pts, Color(0.05, 0.02, 0.02, 0.9), edge)


## The Sworn's sigil: a small sunburst (the ashen sun over the chapel's altar).
func _sigil(c: Vector2, size: float, col: Color) -> void:
	for k in 8:
		var d := Vector2.from_angle(k * TAU / 8.0)
		draw_line(c + d * size * 0.45, c + d * size * (1.0 if k % 2 == 0 else 0.75), col, maxf(0.5, size * 0.22))
	draw_circle(c, size * 0.42, col)
	draw_circle(c, size * 0.2, col.darkened(0.5))


## A gun drawn with an outline and a lit top edge.
func _gun(r: Rect2, col: Color) -> void:
	draw_rect(r.grow(0.7), Color(0.02, 0.02, 0.02))
	draw_rect(r, col)
	draw_line(r.position + Vector2(0.5, 0.6), Vector2(r.end.x - 0.5, r.position.y + 0.6), col.lightened(0.4), 0.7)


## A Sworn warrior from above: a power plant on his back venting heat, a sculpted
## breastplate with the sunburst sigil, great rounded pauldrons rimmed in gold, armoured
## arms holding his weapon, and a helmet with glowing eye lenses. The heavy-armoured
## Pyre Wardens and Bastion Brothers are bulkier still.
func _draw_sworn() -> void:
	var coat: Color = colors.coat
	var arm: Color = colors.armour
	var trim: Color = colors.trim
	var r := radius
	var ld := Vector2(-0.6, -0.8).rotated(-facing)  # the light, top-left on screen, in the body's frame
	var bastion: bool = data.get("bastion", false)
	var bulk := 1.2 if bastion else 1.0
	var gunmetal := Color(0.24, 0.23, 0.23)
	var dark := Color(0.05, 0.02, 0.02, 0.9)
	var hurt := float(max_hp - hp) / float(max_hp)
	# a leader's cloak hanging behind
	if is_leader:
		var cape := PackedVector2Array([Vector2(-2, -r * 0.82), Vector2(-r * 1.6, -r * 0.72), Vector2(-r * 2.0, -r * 0.2),
				Vector2(-r * 2.05, r * 0.25), Vector2(-r * 1.6, r * 0.72), Vector2(-2, r * 0.82)])
		draw_colored_polygon(cape, coat.darkened(0.35))
		var hem := cape.slice(1, 5)
		draw_polyline(hem, trim.darkened(0.15), 1.2)
		draw_line(Vector2(-r * 0.9, -r * 0.5), Vector2(-r * 1.7, -r * 0.1), coat.darkened(0.5), 0.7)  # folds
		draw_line(Vector2(-r * 0.9, r * 0.5), Vector2(-r * 1.7, r * 0.15), coat.darkened(0.5), 0.7)
	# on his back: fuel tanks for the Pyre Warden, otherwise the armour's power plant
	if kind == "pyre_warden":
		for sgn in [-1.0, 1.0]:
			var tc := Vector2(-r * 0.95, sgn * r * 0.38)
			_plate(tc, r * 0.4, r * 0.34, Color(0.42, 0.36, 0.24), ld)
			draw_line(tc + Vector2(-r * 0.15, -r * 0.3), tc + Vector2(-r * 0.15, r * 0.3), Color(0.2, 0.16, 0.1), 1.0)  # band
		draw_line(Vector2(-r * 0.7, 0), Vector2(r * 0.3, r * 0.45), Color(0.12, 0.1, 0.08), 2.0)  # fuel hose
		draw_line(Vector2(-r * 0.7, 0), Vector2(r * 0.3, r * 0.45), Color(0.3, 0.26, 0.2), 0.8)
	else:
		var pack := PackedVector2Array([Vector2(-r * 0.4, -r * 0.6), Vector2(-r * 1.05, -r * 0.55), Vector2(-r * 1.15, 0),
				Vector2(-r * 1.05, r * 0.55), Vector2(-r * 0.4, r * 0.6)])
		draw_colored_polygon(pack, arm.darkened(0.15))
		var pk := pack.duplicate()
		pk.append(pack[0])
		draw_polyline(pk, dark, 0.9)
		for k in 3:  # cooling vanes
			draw_line(Vector2(-r * (0.55 + k * 0.15), -r * 0.35), Vector2(-r * (0.55 + k * 0.15), r * 0.35), arm.darkened(0.45), 0.6)
		for sgn in [-1.0, 1.0]:  # exhaust stacks glowing with heat
			var ex := Vector2(-r * 1.0, sgn * r * 0.33)
			draw_circle(ex, r * 0.2, Color(1.0, 0.5, 0.15, 0.25))
			draw_circle(ex, r * 0.15, Color(0.08, 0.05, 0.04))
			draw_circle(ex, r * 0.08, Color(1.0, 0.6, 0.25))
		if data.get("loader", false):
			_gun(Rect2(-r * 1.25, -r * 0.45, r * 0.5, r * 0.9), Color(0.36, 0.32, 0.22))  # ammunition crate
			draw_line(Vector2(-r * 0.8, -r * 0.2), Vector2(1, r * 0.5), Color(0.75, 0.6, 0.3), 1.2)  # belt
	# the torso: a sculpted breastplate with the sigil on it
	_plate(Vector2.ZERO, r * 0.6 * bulk, r * 0.8 * bulk, coat, ld)
	draw_colored_polygon(_ell(Vector2(r * 0.18, 0), r * 0.28 * bulk, r * 0.5 * bulk, 14), coat.lightened(0.08))
	draw_line(Vector2(r * 0.05, -r * 0.55 * bulk), Vector2(r * 0.05, r * 0.55 * bulk), trim.darkened(0.25), 0.8)  # plastron edge
	_sigil(Vector2(r * 0.3, -r * 0.28), r * 0.18, trim)
	if bastion:
		for k in 2:  # extra overlapping plates on the heavy armour
			draw_arc(Vector2(-r * 0.1, 0), r * (0.45 + k * 0.15), -1.2, 1.2, 10, coat.darkened(0.35), 1.0)
	# the arms: shoulders to hands on the weapon
	var bladed := kind == "oathblade" or kind == "blade_champion"
	var rear_hand := Vector2(r * 0.3, r * 0.3)
	var fore_hand := Vector2(r * 0.85, r * 0.2) if not bladed else Vector2(r * 0.25, -r * 0.75)
	for pair in [[Vector2(0, r * 0.62 * bulk), rear_hand], [Vector2(0, -r * 0.62 * bulk), fore_hand]]:
		draw_line(pair[0], pair[1], dark, r * 0.36 * bulk + 1.4)
		draw_line(pair[0], pair[1], arm, r * 0.36 * bulk)
		draw_line(pair[0], pair[1], arm.lightened(0.2), r * 0.1)
		draw_circle(pair[1], r * 0.2 * bulk, arm.lightened(0.05))  # gauntlet
		draw_arc(pair[1], r * 0.2 * bulk, 0, TAU, 10, dark, 0.7)
	# the weapon
	if heavy:
		_draw_heavy_gun(Color(0.4, 0.38, 0.37), trim, 7.0, r + 21.0, true)
	elif kind == "pyre_warden":
		_gun(Rect2(r * 0.1, 1.0, r + 8.0, 5.5), gunmetal)  # the projector
		_gun(Rect2(r + 7.0, 0.2, 4.0, 7.0), trim.darkened(0.3))  # nozzle
		_draw_pilot_light(Vector2(r + 12.5, 3.6))
	elif kind == "bastion":
		for k in 3:  # the hail cannon's spinning barrels
			_gun(Rect2(r * 0.3, -0.6 + k * 2.6, r + 11.0, 1.8), gunmetal.lightened(0.05 * k))
		_gun(Rect2(r * 0.05, -1.4, r * 0.75, 9.0), gunmetal.darkened(0.1))  # housing
		_gun(Rect2(r + 10.0, -1.0, 2.5, 8.2), trim.darkened(0.2))
		draw_circle(Vector2(r * 0.4, 9.5), r * 0.28, Color(0.34, 0.3, 0.22))  # drum
	elif bladed:
		_gun(Rect2(r * 0.3, 2.0, r * 0.75, 3.2), gunmetal)  # pistol
		_gun(Rect2(r * 1.0, 1.6, 2.2, 4.0), trim.darkened(0.2))
		var great := kind == "blade_champion"
		_draw_blade(fore_hand, r * (2.1 if great else 1.7), 2.6 if great else 2.0,
				Color(0.8, 0.82, 0.86), trim, true, Color(0.55, 0.8, 1.0, 0.8))
	elif data.get("loader", false):
		_gun(Rect2(r * 0.3, 2.0, r * 0.75, 3.2), gunmetal)  # pistol
	elif kind == "cannoneer":
		for k in 3:
			_gun(Rect2(r * 0.4, 0.6 + k * 2.0, r + 8.0, 1.6), gunmetal)
		_gun(Rect2(r * 0.1, 0.0, r * 0.7, 7.0), gunmetal.darkened(0.1))
		_gun(Rect2(r + 7.0, 0.2, 2.5, 6.8), trim.darkened(0.2))
	elif kind == "breacher":
		_gun(Rect2(r * 0.2, 0.8, r + 6.0, 5.0), gunmetal)
		for k in 3:  # glowing fusion coils
			draw_rect(Rect2(r * 0.6 + k * 3.0, 1.0, 1.2, 4.6), Color(0.55, 0.85, 1.0, 0.85))
		draw_circle(Vector2(r + 7.5, 3.3), 3.4, Color(0.5, 0.8, 1.0, 0.25))
		draw_circle(Vector2(r + 7.5, 3.3), 2.0, Color(0.75, 0.92, 1.0))
	else:
		# mass-reactive carbine: drum magazine, top rail, gilded muzzle
		_gun(Rect2(r * 0.15, 1.4, r + 6.5, 3.6), gunmetal)
		draw_circle(Vector2(r * 0.55, 6.2), 2.3, Color(0.3, 0.27, 0.22))
		draw_arc(Vector2(r * 0.55, 6.2), 2.3, 0, TAU, 10, dark, 0.6)
		_gun(Rect2(r + 5.5, 1.0, 2.6, 4.4), trim.darkened(0.15))
	# pauldrons: great rounded shoulder plates, rimmed in gold, the sigil on the left
	for sgn in [-1.0, 1.0]:
		var pc := Vector2(-r * 0.05, sgn * r * 0.72 * bulk)
		var prx := r * 0.36 * bulk  # flatter front to back, wide across the shoulder
		var pry := r * 0.4 * bulk
		_plate(pc, prx, pry, coat.lightened(0.04), ld)
		draw_arc(pc, pry * 1.02, -PI * 0.5 + sgn * PI * 0.5 - 1.3, -PI * 0.5 + sgn * PI * 0.5 + 1.3, 12, trim, 1.6 if bastion or is_leader else 1.2)
		if bastion:
			draw_arc(pc, pry * 0.6, 0, TAU, 12, coat.darkened(0.3), 1.0)
		if sgn < 0.0:
			_sigil(pc + Vector2(0, -pry * 0.1), pry * 0.38, trim)
		elif is_leader:
			draw_line(pc + Vector2(-prx * 0.5, 0), pc + Vector2(prx * 0.5, 0), Color(0.95, 0.9, 0.8), 1.4)  # a rank stripe
		if hurt > 0.0:  # battle damage: gouges and scorching
			for k in int(hurt * 4.0) + 1:
				var q := pc + Vector2(cos(k * 2.1 + sgn), sin(k * 1.7)) * pry * 0.5
				draw_line(q, q + Vector2(1.6, 0.8), Color(0.08, 0.05, 0.05), 0.8)
				draw_circle(q + Vector2(0.8, 0.4), 1.0, Color(0.05, 0.04, 0.03, 0.5))
	# the helmet: a smooth dome with a grilled faceplate and glowing eye lenses
	var hc := Vector2(r * 0.12, 0)
	var hr := r * (0.32 if bastion else 0.38)
	if bastion:
		draw_colored_polygon(_ell(hc - Vector2(r * 0.08, 0), hr * 1.35, hr * 1.55, 14), coat.darkened(0.25))  # armoured collar
	_plate(hc, hr, hr * 0.92, arm, ld)
	var face := PackedVector2Array([hc + Vector2(hr * 0.35, -hr * 0.6), hc + Vector2(hr * 1.05, -hr * 0.3),
			hc + Vector2(hr * 1.1, 0), hc + Vector2(hr * 1.05, hr * 0.3), hc + Vector2(hr * 0.35, hr * 0.6)])
	draw_colored_polygon(face, arm.darkened(0.35))
	for k in 3:  # breathing grille
		draw_line(hc + Vector2(hr * 0.85, -hr * 0.18 + k * hr * 0.18), hc + Vector2(hr * 1.05, -hr * 0.18 + k * hr * 0.18), Color(0.02, 0.01, 0.01), 0.5)
	for sgn in [-1.0, 1.0]:
		var eye := hc + Vector2(hr * 0.6, sgn * hr * 0.32)
		draw_circle(eye, hr * 0.32, Color(1.0, 0.25, 0.1, 0.3))
		draw_circle(eye, hr * 0.17, Color(1.0, 0.35, 0.15))
		draw_circle(eye - Vector2(0, hr * 0.05), hr * 0.07, Color(1.0, 0.85, 0.6))
	if is_leader:  # a crest of red horsehair running back over the helmet
		draw_line(hc - Vector2(hr * 0.1, 0), hc - Vector2(hr * 1.7, 0), dark, 2.6)
		draw_line(hc - Vector2(hr * 0.1, 0), hc - Vector2(hr * 1.7, 0), Color(0.75, 0.12, 0.08), 1.8)
		draw_line(hc - Vector2(hr * 0.2, 0.3), hc - Vector2(hr * 1.5, 0.3), Color(0.95, 0.35, 0.25), 0.5)
	else:
		draw_line(hc - Vector2(hr * 0.8, 0), hc + Vector2(hr * 0.3, 0), trim.darkened(0.3), 1.0)  # a ridge


## The mortar: set up, a base plate on the ground in front of him with the tube on its bipod,
## pointing up and out towards the target (a flash and smoke at the muzzle as it fires);
## on the move, the tube carried over his shoulder.
func _draw_mortar(r: float) -> void:
	var metal := Color(0.22, 0.23, 0.21)
	var piece := sprite_tex("mortar_tube") if body_sprite() != null and main.camera.zoom.x >= LOD_ZOOM else null
	if piece:
		# baked: carried on his shoulder (in his own image), or set up on its plate in front of him
		if mortar_set >= 0.5:
			var tf := get_meta("body_tf") as Transform2D
			draw_set_transform(tf.origin, tf.get_rotation(), Vector2.ONE)
			draw_texture_rect(piece, sprite_rect(piece), false)
			if flash > 0.0:
				var muzzle := Vector2(r + 14.0, 0.0)
				draw_circle(muzzle, 5.0, Color(1.0, 0.85, 0.5, 0.9))
				draw_circle(muzzle + Vector2(4, 0), 6.0, Color(0.7, 0.68, 0.64, 0.6))
			draw_set_transform_matrix(tf)
		return
	if mortar_set >= 0.5:
		var plate := Vector2(r + 5.0, 0.0)
		draw_circle(plate + Vector2(1.5, 2), 4.6, Color(0, 0, 0, 0.3))
		draw_circle(plate, 4.2, Color(0.3, 0.3, 0.28))
		draw_arc(plate, 4.2, 0, TAU, 12, Color(0.1, 0.1, 0.09), 0.8)
		var muzzle := plate + Vector2(9.0, 0.0)
		draw_line(plate + Vector2(5.0, -3.5), plate + Vector2(5.0, 3.5), metal, 1.2)  # the bipod
		draw_line(plate, muzzle, Color(0, 0, 0, 0.35), 5.0)
		draw_line(plate, muzzle, metal, 3.6)
		draw_line(plate + Vector2(1, -1), muzzle + Vector2(0, -1), metal.lightened(0.25), 0.8)
		draw_circle(muzzle, 2.2, metal.lightened(0.1))
		draw_circle(muzzle, 1.1, Color(0.04, 0.04, 0.04))
		if flash > 0.0:
			draw_circle(muzzle, 5.0, Color(1.0, 0.85, 0.5, 0.9))
			draw_circle(muzzle + Vector2(4, 0), 6.0, Color(0.7, 0.68, 0.64, 0.6))
	else:
		draw_line(Vector2(-r * 0.7, -r * 0.55), Vector2(r * 0.8, -r * 0.95), Color(0, 0, 0, 0.3), 4.4)
		draw_line(Vector2(-r * 0.7, -r * 0.6), Vector2(r * 0.8, -r * 1.0), metal, 3.4)


## A heavy gun: a long, thick barrel; standing on a tripod once it's set up (legs splay
## out as it goes up). Laser: a glowing lens. Bullets: a drum and belt.
func _draw_heavy_gun(body: Color, tip: Color, w: float, length: float, belt := false) -> void:
	var y := 2.0
	# a shadow on the ground under the gun, so it stands out from the man
	draw_rect(Rect2(2.0, y - w * 0.5 + 2.5, length, w), Color(0, 0, 0, 0.35))
	_draw_tripod(length)
	# outline, then the body: receiver at the back, a perforated cooling jacket, the barrel
	draw_rect(Rect2(-0.8, y - w * 0.5 - 0.8, length + 1.6, w + 1.6), Color(0.02, 0.02, 0.02))
	draw_rect(Rect2(0, y - w * 0.5, length, w), body)
	draw_rect(Rect2(0, y - w * 0.5 - 1.0, length * 0.38, w + 2.0), body.lightened(0.1))  # receiver
	draw_rect(Rect2(-0.8, y - w * 0.5 - 1.8, length * 0.38 + 1.6, w + 3.6), Color(0.02, 0.02, 0.02), false, 0.8)
	var jx := length * 0.42
	while jx < length * 0.88:  # cooling holes along the jacket
		draw_circle(Vector2(jx, y), w * 0.17, body.darkened(0.6))
		jx += w * 0.75
	draw_line(Vector2(1, y - w * 0.32), Vector2(length - 1, y - w * 0.32), body.lightened(0.45), 0.9)  # light along the top
	draw_rect(Rect2(length * 0.12, y - w * 0.5 - 2.6, length * 0.16, 1.6), body.darkened(0.3))  # carry handle
	draw_rect(Rect2(length - 2.5, y - w * 0.5 - 1.2, 4.0, w + 2.4), body.lightened(0.2))  # muzzle brake
	draw_rect(Rect2(length - 2.5, y - w * 0.5 - 1.2, 4.0, w + 2.4), Color(0.02, 0.02, 0.02), false, 0.7)
	if belt:
		draw_rect(Rect2(length * 0.18, y + w * 0.5, w * 1.2, w * 1.0), Color(0.36, 0.32, 0.22))  # ammo box
		for k in 4:  # the belt feeding in
			draw_rect(Rect2(length * 0.18 + k * 1.6, y + w * 0.5 - 1.0, 1.0, 1.4), Color(0.75, 0.6, 0.3))
	else:
		draw_circle(Vector2(length + 1.5, y), w * 0.5, tip)  # the focusing lens
		draw_circle(Vector2(length + 1.5, y), w * 0.95, Color(tip, 0.3))
		draw_line(Vector2(length * 0.2, y + w * 0.5 + 0.5), Vector2(-3, y + w), Color(0.15, 0.13, 0.1), 1.4)  # power cable


## The heavy gun's tripod, its legs splaying out as it's set up: two forward, one back.
func _draw_tripod(length: float, x0 := 0.0, sturdy := false) -> void:
	if setup_t <= 0.0:
		return
	var pivot := Vector2(x0 + length * (0.45 if sturdy else 0.62), 2.0)
	var reach := (11.0 if sturdy else 12.0) * (0.4 + setup_t * 0.6)
	var dark := Color(0.03, 0.03, 0.03, 0.9)
	var steel := Color(0.3, 0.3, 0.28)
	var spread := (0.45 + setup_t * 0.2) if sturdy else (0.8 + setup_t * 0.35)  # front legs splay forward, the third goes back
	for a in [-spread, spread, PI]:
		var foot: Vector2 = pivot + Vector2.from_angle(a) * reach * (0.85 if a == PI else 1.0)
		draw_line(pivot, foot, dark, 3.2 if sturdy else 3.0)
		draw_line(pivot, foot, steel, 1.6 if sturdy else 1.5)
		draw_line(pivot + (foot - pivot) * 0.15, pivot + (foot - pivot) * 0.85, steel.lightened(0.25), 0.5)  # light along each leg
		draw_circle(foot, 1.9 if sturdy else 1.6, dark)  # the foot pads
		draw_circle(foot, 1.1, steel.darkened(0.2))
	draw_circle(pivot, 2.4, dark)  # the head the gun swings on
	draw_circle(pivot, 1.5, steel)


## His baked body (see body_sprite), with what moves drawn over it: the tripod under a
## heavy gun, a drawn blade, the pyre warden's pilot flame.
func _draw_sprite_body(tex: CanvasTexture) -> void:
	var r := radius
	var rect := sprite_rect(tex, prone_sprite())
	if heavy and setup_t > 0.0:
		# set up: the gun stands on its own tripod in front of him, his hands on its grips (it
		# doesn't twist with him or squash when he lies down)
		var gun := sprite_tex("hwgun_" + gunner_kind())
		var gx := deploy_gap()
		var tf := get_meta("body_tf") as Transform2D
		draw_set_transform(tf.origin, tf.get_rotation(), Vector2.ONE)
		_draw_tripod(r + (21.0 if faction == "sworn" else 19.0), gx, true)
		if gun:
			draw_texture_rect(gun, Rect2(sprite_rect(gun).position + Vector2(gx, 0), gun.diffuse_texture.get_size() / SPRITE_PX), false)
		draw_set_transform_matrix(tf)
	if swings_arm() and sword.drawn():
		_draw_sword_arm()  # (under him: his shoulder plate covers the top of it)
	_draw_rise_fade(false)
	var crawling := _crawl_mesh(Crawl.Layer.BODY)
	if crawling != null:
		draw_mesh(crawling, tex)
	else:
		draw_texture_rect(tex, rect, false)
	_draw_rise_fade(true)
	var flat := prone_sprite()  # lying down, his off hand is out in front of him (tools/sprites/infantry.py PRONE_BLADE_HAND)
	if sword:
		var b: Dictionary = BLADES[kind]
		if swings_arm() and sword.drawn():
			_draw_swung_blade(b)
		else:
			_draw_blade(Crawl.point(self, Vector2(r * 1.7, -r * 0.8)) if flat \
					else Vector2(r * 1.25, -r * 0.85) if drawn_posture() == "rise" else Vector2(r * 0.35, -r * 0.7), r * b.length, b.width,
					b.steel, b.hilt, b.guard, b.glow)
	elif kind == "pyre_warden":
		_draw_pilot_light(Crawl.point(self, Vector2(r + (26.8 if flat else 19.3 if drawn_posture() == "rise" else 12.9 if kneel_sprite() else 11.3), 3.6)))


## The flame projector's pilot light: a small, dim flicker at the nozzle.
func _draw_pilot_light(at: Vector2) -> void:
	var f := 0.75 + 0.25 * sin(walk * 3.0 + float(pool_seed % 7))
	draw_circle(at, 1.4 * f, Color(1.0, 0.55, 0.2, 0.22))
	draw_circle(at, 0.7 * f, Color(0.55, 0.75, 1.0, 0.55))


## The blades drawn over the baked pictures (length in radii). glow: the faint field on its edge.
const BLADES := {
	"raider": {"length": 0.9, "width": 1.2, "steel": Color(0.52, 0.52, 0.5), "hilt": Color(0.24, 0.18, 0.12), "guard": false, "glow": Color(0, 0, 0, 0)},
	"raider_sgt": {"length": 1.5, "width": 1.5, "steel": Color(0.52, 0.52, 0.5), "hilt": Color(0.24, 0.18, 0.12), "guard": true, "glow": Color(0, 0, 0, 0)},
	"oathblade": {"length": 1.7, "width": 1.9, "steel": Color(0.56, 0.58, 0.6), "hilt": Color(0.2, 0.18, 0.17), "guard": true, "glow": Color(0.5, 0.75, 1.0, 0.22)},
	"blade_champion": {"length": 2.1, "width": 2.4, "steel": Color(0.56, 0.58, 0.6), "hilt": Color(0.2, 0.18, 0.17), "guard": true, "glow": Color(0.5, 0.75, 1.0, 0.22)},
}
const ARM_LENGTH := {"sworn": 7.5, "legion": 6.0}  # each half of the sword arm (tools/sprites/infantry.py)


## Is his sword arm moved by his Swordplay (on his feet or kneeling, with his baked picture)?
func swings_arm() -> bool:
	return sword != null and drawn_posture() != "prone" and drawn_posture() != "rise" and body_sprite() != null


## A pose's place for his hand, in his own frame.
func _sword_hand(pose: Array) -> Vector2:
	return Vector2(pose[0], pose[1]) * radius + Vector2(3.0 if drawn_posture() == "crouch" else 0.0, 0.0)  # (kneeling, he leans forward)


## The blade's shadow on the ground, and the arm that holds it: two baked pieces from the shoulder
## to the hand, drawn shorter as the arm folds, its elbow out to the side.
func _draw_sword_arm() -> void:
	var tf := get_meta("body_tf") as Transform2D
	var hand := _sword_hand(sword.pose)
	var b: Dictionary = BLADES[kind]
	var tip: Vector2 = hand + Vector2.from_angle(sword.pose[2]) * radius * b.length * sword.pose[3]
	var fall := (SunShadow.SUN * 5.0).rotated(-tf.get_rotation())
	draw_line(hand + fall, tip + fall, Color(0, 0, 0, 0.22), b.width + 0.6)
	var shoulder := Vector2(0.5 if faction == "sworn" else 0.2, -7.3 if faction == "sworn" else -5.7) + Vector2(3.0 if drawn_posture() == "crouch" else 0.0, 0.0)
	var full: float = ARM_LENGTH[faction]
	var to := hand - shoulder
	var d := maxf(to.length(), 0.1)
	var half := clampf(d * 0.56, full * 0.42, full)
	var out := to.orthogonal() / d
	if out.dot(Vector2(-0.4, -1.0)) < 0.0:
		out = -out
	var elbow := shoulder + to * 0.5 + out * sqrt(maxf(half * half - d * d * 0.25, 0.0))
	for seg in [["upper", shoulder, elbow], ["fore", elbow, hand]]:
		var t := sprite_tex("arm_%s_%s" % [faction, seg[0]])
		if t == null:
			continue
		var v: Vector2 = seg[2] - seg[1]
		draw_set_transform_matrix(tf * Transform2D(v.angle(), Vector2(v.length() / full, 1.0), 0.0, seg[1]))
		draw_texture_rect(t, Rect2(Vector2(-3, -3), t.diffuse_texture.get_size() / SPRITE_PX), false)
	draw_set_transform_matrix(tf)


## The blade where his Swordplay has it, with the blur of its path behind it.
func _draw_swung_blade(b: Dictionary) -> void:
	var length: float = radius * b.length
	var trail := sword.trail()
	if trail.size() > 1:
		var pts := PackedVector2Array()
		var cols := PackedColorArray()
		var index := PackedInt32Array()
		var tint := Color(0.62, 0.82, 1.0) if faction == "sworn" else Color(0.85, 0.85, 0.85)
		var strength := (0.62 if sword.fighting else 0.42) if faction == "sworn" else 0.25
		for i in trail.size():
			var p: Array = trail[i]
			var back: float = p[4] - sword.pose[4]  # (his body has turned since)
			var h := _sword_hand(p).rotated(back)
			var v: Vector2 = Vector2.from_angle(p[2] + back) * length * p[3]
			var fade := 1.0 - float(i) / (trail.size() - 1)
			pts.append(h + v * 0.35)
			pts.append(h + v)
			cols.append(Color(tint, 0.0))
			cols.append(Color(tint, strength * fade * fade))
			if i > 0:
				var j := i * 2
				index.append_array([j - 2, j - 1, j, j - 1, j + 1, j])
		RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), index, pts, cols)
	var a: float = sword.pose[2]
	var l: float = sword.pose[3]
	_blade_at(_sword_hand(sword.pose), a if l >= 0.0 else a + PI, length, b.width, b.steel, b.hilt, b.guard,
			b.glow if in_melee or charging != null or not sword.move.is_empty() else Color(0, 0, 0, 0), absf(l))


## A blade in the hand of a man lying down, or drawn without pictures: held point-forward ready, swept across in a blow, and
## carried down by his side when there's no close fight.
func _draw_blade(hand: Vector2, length: float, width: float, steel: Color, hilt: Color, guard: bool, glow := Color(0, 0, 0, 0)) -> void:
	var ready := in_melee or charging != null
	if not ready and glow.a <= 0.0 and swing <= 0.0:
		# in its scabbard at his hip: dark leather with a steel tip, the grip showing
		var s0 := Vector2(-radius * 0.5, radius * 0.7)
		var s1 := s0 + Vector2(length * 0.7, radius * 0.25)
		var sd := (s1 - s0).normalized()
		draw_line(s0, s1, Color(0.06, 0.05, 0.04, 0.8), width + 1.4)
		draw_line(s0, s1, hilt.darkened(0.3), width + 0.5)
		draw_line(s1 - sd * 1.6, s1, Color(0.36, 0.36, 0.35), width + 0.5)  # the chape
		draw_line(s0, s0 - sd * 2.6, Color(0.1, 0.09, 0.08), width * 0.8)  # grip
		return
	var a := -0.25 if ready else -0.75  # point forward, or held low and ready
	if swing > 0.0:
		a = lerpf(-1.4, 0.9, 1.0 - swing)  # the slash sweeps across in front of him
	_blade_at(hand, a, length, width, steel, hilt, guard, glow if ready else Color(0, 0, 0, 0))
	if swing > 0.5:  # the blur of the blow
		draw_arc(hand, length * 0.85, a - 0.9, a, 8, Color(0.85, 0.85, 0.85, (swing - 0.5) * 0.3), 1.0)


## A blade with its hilt in `hand`, pointing along a. tilt: how much of its length shows (1 level,
## 0 pointing straight up).
func _blade_at(hand: Vector2, a: float, length: float, width: float, steel: Color, hilt: Color, guard: bool, glow: Color, tilt := 1.0) -> void:
	var dir := Vector2.from_angle(a)
	var n := dir.orthogonal()
	length = maxf(length * tilt, 2.2)
	var base := hand + dir * 1.0
	var tip := hand + dir * length
	var hw := width * 0.5
	var shoulder := base + dir * (length - 1.0) * 0.8  # where the blade starts to narrow to the point
	var blade := PackedVector2Array([base + n * hw, shoulder + n * hw * 0.75, tip, shoulder - n * hw * 0.75, base - n * hw])
	if glow.a > 0.0:
		# a faint field crackling round the edge
		var g := PackedVector2Array([base + n * (hw + 1.0), shoulder + n * (hw + 0.9), tip + dir * 1.0, shoulder - n * (hw + 0.9), base - n * (hw + 1.0)])
		draw_colored_polygon(g, glow)
	var outline := PackedVector2Array([base + n * (hw + 0.4), shoulder + n * (hw * 0.75 + 0.4), tip + dir * 0.5, shoulder - n * (hw * 0.75 + 0.4), base - n * (hw + 0.4)])
	draw_colored_polygon(outline, Color(0.03, 0.03, 0.03, 0.75))
	draw_colored_polygon(blade, steel.darkened(0.2))  # the far bevel, in shade
	draw_colored_polygon(PackedVector2Array([base + n * hw, shoulder + n * hw * 0.75, tip, shoulder, base]), steel.lightened(0.12))  # the near bevel
	draw_line(base + dir * 1.2, base + dir * length * 0.55, steel.darkened(0.45), maxf(0.35, width * 0.16))  # the fuller
	# hilt: a crossguard, a leather grip and a pommel
	if guard:
		draw_line(hand + n * (hw + 1.5), hand - n * (hw + 1.5), Color(0.04, 0.04, 0.04), 1.8)
		draw_line(hand + n * (hw + 1.2), hand - n * (hw + 1.2), Color(0.32, 0.3, 0.28), 1.0)
	draw_line(hand - dir * 3.0 * tilt, hand, Color(0.04, 0.04, 0.04), width * 0.7 + 1.0)
	draw_line(hand - dir * 2.8 * tilt, hand, hilt, width * 0.7)
	draw_circle(hand - dir * 3.2 * tilt, width * 0.45 + 0.3, Color(0.3, 0.29, 0.27))


var pool_seed := randi()
var bleeding := 0.0
var bleed_step := 0.0


## Each body lies in its own pool: an irregular shape of varying size, darker at
## the middle, sometimes with a smear where he fell or spatter around it.
func _draw_corpse() -> void:
	var blood: Color = colors.blood
	var rng := RandomNumberGenerator.new()
	rng.seed = pool_seed
	var size := radius * rng.randf_range(0.7, 1.6)
	blood = blood.darkened(0.55)  # pooled blood is dark, almost black at the middle
	var centre := Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0, radius * 0.5)
	var squash := rng.randf_range(0.55, 1.0)
	var rot := rng.randf() * TAU
	for layer in 2:
		var pts := PackedVector2Array()
		var lr := size * (1.0 if layer == 0 else rng.randf_range(0.45, 0.65))
		var n := 14
		for i in n:
			var a := i * TAU / n
			var rr := lr * rng.randf_range(0.65, 1.2)
			pts.append(centre + Vector2(cos(a) * rr, sin(a) * rr * squash).rotated(rot))
		draw_colored_polygon(pts, Color(blood.darkened(layer * 0.3), 0.6 + layer * 0.2))
	for i in rng.randi_range(0, 3):  # lobes where it ran out across the ground
		var a := rng.randf() * TAU
		draw_circle(centre + Vector2.from_angle(a) * size * rng.randf_range(0.7, 1.1), size * rng.randf_range(0.2, 0.4), Color(blood, 0.55))
	if rng.randf() < 0.4:  # a smear where he slumped
		var a := rng.randf() * TAU
		draw_line(centre, centre + Vector2.from_angle(a) * size * rng.randf_range(1.5, 2.5), Color(blood.darkened(0.2), 0.5), size * 0.4)
	for i in rng.randi_range(0, 5):  # spatter
		draw_circle(Vector2.from_angle(rng.randf() * TAU) * size * rng.randf_range(1.2, 2.2), rng.randf_range(0.5, 1.2), Color(blood, 0.6))
	var bs := body_sprite() if main.camera.zoom.x >= LOD_ZOOM else null
	if bs != null:
		# face down where he fell, sprawled (his lying-down image, legs and all, when there is one)
		var piece := ""  # the heavy gun or mortar he had set up: left standing where it was, not on his back too
		if heavy and setup_t > 0.0:
			piece = "hwgun_" + gunner_kind()
		elif mortar and mortar_set >= 0.5:
			piece = "mortar_tube"
		if piece != "" and not gun_taken and sprite_tex(piece) != null:
			draw_set_transform(Vector2.ZERO, facing, Vector2.ONE)
			var pr := sprite_rect(sprite_tex(piece))
			pr.position.x += deploy_gap() if heavy else 0.0
			draw_texture_rect(sprite_tex(piece), pr, false, Color(0.7, 0.68, 0.66))
		var flat_name := "soldier_" + (gunner_kind() if heavy else kind) + "_prone"
		if (piece != "" or gun_taken) and sprite_tex(flat_name + "_set") != null:
			flat_name += "_set"
		var flat := sprite_tex(flat_name)
		draw_set_transform(Vector2.ZERO, facing + 2.2, Vector2.ONE if flat else Vector2(1.0, 0.85))
		draw_texture_rect(flat if flat else bs, sprite_rect(flat, true) if flat else sprite_rect(bs), false, Color(0.5, 0.46, 0.43))
		return
	draw_set_transform(Vector2.ZERO, facing + 2.2, Vector2(1.3, 0.75))
	var coat: Color = colors.coat
	draw_circle(Vector2.ZERO, radius * 0.85, coat.darkened(0.45))
	draw_circle(Vector2(radius * 0.9, 1), radius * 0.4, Color(colors.armour).darkened(0.4))
