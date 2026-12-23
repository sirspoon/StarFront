class_name BattleSummary
extends PanelContainer
## The screen after a battle: who won and why, then a table of how each unit did, one side at a
## time (yours first). The best figure in each column is lit. The table scrolls (MenuScroll)
## between the headings and the buttons, which are always in view.

const GOLD := Color(1.0, 0.82, 0.38)
const DIM := Color(0.62, 0.58, 0.5)
const NAME_W := 300.0
## Heading, width, key. All but the first few say how the unit came out of it.
const COLUMNS := [["Men killed", 92.0, "men"], ["Vehicles", 80.0, "vehicles"], ["Damage", 80.0, "damage"],
		["Objective", 88.0, "held"], ["Dead", 62.0, "dead"], ["Fled", 62.0, "fled"], ["Left", 96.0, "left"]]
const BEST := ["men", "vehicles", "damage", "held"]

var main: Node
var scroll: MenuScroll
var back: Button = null  # brings the summary back after a look at the battlefield


## head: VICTORY and so on; reason: why it ended.
func setup(m: Node, head: String, reason: String) -> void:
	main = m
	set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	grow_horizontal = Control.GROW_DIRECTION_BOTH
	grow_vertical = Control.GROW_DIRECTION_BOTH
	var touch: bool = main.touch_mode
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	add_child(v)
	_text(v, head, 26, Color(0.85, 0.7, 0.4))
	var t := int(main.time)
	_text(v, "%s   Battle time %d:%02d." % [reason, t / 60, t % 60], 15, Color(0.92, 0.88, 0.78))
	var tabs := HBoxContainer.new()
	tabs.alignment = BoxContainer.ALIGNMENT_CENTER
	tabs.add_theme_constant_override("separation", 6)
	v.add_child(tabs)
	var group := ButtonGroup.new()
	for team in [main.player_team, 1 - main.player_team]:
		var b := Button.new()
		b.text = _side_text(team)
		b.toggle_mode = true
		b.button_group = group
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(300, 44 if touch else 32)
		var lit := StyleBoxFlat.new()
		lit.bg_color = Color(0.36, 0.27, 0.13)
		lit.border_color = GOLD
		lit.set_border_width_all(2)
		lit.set_content_margin_all(6)
		b.add_theme_stylebox_override("pressed", lit)
		b.button_pressed = team == main.player_team
		b.pressed.connect(func(): show_side(team))
		tabs.add_child(b)
	var heads := _row()
	_cell(heads, "Unit", NAME_W, DIM, 13, HORIZONTAL_ALIGNMENT_LEFT)
	for c in COLUMNS:
		_cell(heads, c[0], c[1], DIM, 13)
	v.add_child(heads)
	var wide := NAME_W + 30.0
	for c in COLUMNS:
		wide += c[1]
	scroll = MenuScroll.new(v, wide, 2, touch)
	v.add_child(scroll)
	_text(v, "Damage: wounds and hull points taken off the enemy.   Objective: time with men on it.", 12, DIM)
	var buttons := HBoxContainer.new()
	buttons.alignment = BoxContainer.ALIGNMENT_CENTER
	buttons.add_theme_constant_override("separation", 10)
	v.add_child(buttons)
	main.hud._menu_button(buttons, "Look at the battlefield", func(): _look(true))
	main.hud._menu_button(buttons, "Fight again", func(): main.get_tree().reload_current_scene())
	show_side(main.player_team)


func show_side(team: int) -> void:
	for r in scroll.rows.get_children():
		scroll.rows.remove_child(r)
		r.queue_free()
	scroll.scroll_vertical = 0
	var lines: Array = []  # {name, mark, faction, tally..., left text}
	for sq in main.squads:
		if sq.team == team:
			var d: Dictionary = main.record.of(sq).duplicate()
			d.merge(BattleRecord.fate(sq))
			d.squad = sq
			d.name = sq.name
			lines.append(d)
	var s: Dictionary = main.support.info(team)
	var calls: int = s.uses - main.support.left[team]
	if calls > 0:
		var d: Dictionary = main.record.support[team].duplicate()
		d.name = "%s (%d %s)" % [s.name, calls, "call" if calls == 1 else "calls"]
		lines.append(d)
	var best := {}
	for k in BEST:
		best[k] = lines.reduce(func(a, d): return maxf(a, float(d[k])), 0.0)
	for i in lines.size():
		scroll.rows.add_child(_line(lines[i], best, i % 2 == 1))


func _line(d: Dictionary, best: Dictionary, shaded: bool) -> Control:
	var sq: Squad = d.get("squad")
	var gone: bool = sq != null and d.left == 0
	var box := PanelContainer.new()
	box.mouse_filter = Control.MOUSE_FILTER_PASS  # (so a swipe can start on it)
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(1, 0.9, 0.7, 0.06 if shaded else 0.0)
	box.add_theme_stylebox_override("panel", bg)
	var row := _row()
	row.custom_minimum_size = Vector2(0, 40)
	box.add_child(row)
	var ic := UnitMark.new()
	ic.squad = sq
	ic.main = main
	ic.custom_minimum_size = Vector2(38, 38)
	ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(ic)
	var names := VBoxContainer.new()
	names.custom_minimum_size = Vector2(NAME_W - 38.0, 0)
	names.alignment = BoxContainer.ALIGNMENT_CENTER
	names.add_theme_constant_override("separation", -4)
	names.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(names)
	var plain := Color(0.92, 0.88, 0.78)
	_cell(names, d.name, 0.0, DIM if gone else plain, 15, HORIZONTAL_ALIGNMENT_LEFT)
	if d.own > 0:
		_cell(names, "hit its own side: %d lost" % d.own, 0.0, Color(1.0, 0.5, 0.38), 11, HORIZONTAL_ALIGNMENT_LEFT)
	for c in COLUMNS:
		var k: String = c[2]
		var text := ""
		var col := plain
		match k:
			"damage":
				text = GameData.points(d.damage) if d.damage < 10.0 else str(roundi(d.damage))
			"held":
				text = "%d:%02d" % [int(d.held) / 60, int(d.held) % 60] if d.held >= 1.0 else "0"
			"left":
				text = _left_text(sq, d)
				if gone:
					col = Color(1.0, 0.5, 0.38)
			_:
				text = str(d.get(k, ""))
		if text == "0" or (sq == null and k in ["held", "dead", "fled", "left"]):
			text = "–"
			col = DIM
		elif k in BEST and d[k] > 0 and is_equal_approx(float(d[k]), best[k]):
			col = GOLD
		_cell(row, text, c[1], col, 15)
	return box


## A lone vehicle's hull; otherwise how many of the unit are left.
func _left_text(sq: Squad, d: Dictionary) -> String:
	if sq == null:
		return ""
	if d.left == 0:
		return "None" if d.fled > 0 or not sq.members[0].is_vehicle else ("Wrecked" if sq.members.size() == 1 else "None")
	if sq.members.size() == 1 and sq.members[0].is_vehicle:
		return "Hull %d%%" % maxi(1, roundi(100.0 * sq.members[0].hp / sq.members[0].max_hp))
	return "%d of %d" % [d.left, sq.members.size()]


func _side_text(team: int) -> String:
	var left := 0
	var all := 0
	for sq in main.squads:
		if sq.team == team:
			left += BattleRecord.fate(sq).left
			all += sq.members.size()
	var whose := "" if main.spectate else ("Your force: " if team == main.player_team else "Enemy: ")
	return "%s%s, %d of %d left" % [whose, GameData.FACTIONS[main.factions[team]].name, left, all]


## Puts the summary away to look round the battlefield, with a button to bring it back.
func _look(on: bool) -> void:
	visible = not on
	if back == null:
		back = Button.new()
		back.text = "Battle summary"
		back.focus_mode = Control.FOCUS_NONE
		back.custom_minimum_size = Vector2(220, 48 if main.touch_mode else 36)
		back.pressed.connect(func(): _look(false))
		get_parent().add_child(back)
		back.grow_horizontal = Control.GROW_DIRECTION_BOTH
		back.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
		back.position.y = 48
	back.visible = on


func _row() -> HBoxContainer:
	var r := HBoxContainer.new()
	r.add_theme_constant_override("separation", 0)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


func _cell(into: Container, text: String, width: float, col: Color, font := 15, align := HORIZONTAL_ALIGNMENT_CENTER) -> void:
	var l := Label.new()
	l.text = text
	l.custom_minimum_size = Vector2(width, 0)
	l.horizontal_alignment = align
	l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	l.add_theme_font_size_override("font_size", font)
	l.add_theme_color_override("font_color", col)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	into.add_child(l)


func _text(into: Container, text: String, font: int, col: Color) -> void:
	_cell(into, text, 0.0, col, font)


## The unit's insignia, as on the zoomed-out map, dimmed if none of it is left.
class UnitMark:
	extends Control
	var squad: Squad
	var main: Node

	func _draw() -> void:
		if squad == null:
			return
		var gone: bool = BattleRecord.fate(squad).left == 0
		main.insignias.draw_mark(self, squad, size * 0.5, minf(size.x, size.y) - 2.0, 0.4 if gone else 1.0)
