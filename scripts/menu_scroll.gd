class_name MenuScroll
extends ScrollContainer
## The scrolling middle of a menu. It takes whatever height the screen leaves after the menu's
## fixed parts (title above, buttons below), so those are always in view, and it stops on whole
## rows, so nothing sits half off the top or bottom. A swipe can start anywhere, on a button too:
## Godot scrolls and drops the button press once the finger has moved past the dead zone.

const EDGE := 12.0     # clear space between the menu and the screen's top and bottom
const FRAME := 20.0    # the menu panel's own border and margins

var column: Control            # the whole column this sits in (title, this, buttons)
var rows: VBoxContainer
var _last := 0
var _still := 0.0
var _snap: Tween = null


func _init(in_column: Control, width: float, gap: int, touch: bool) -> void:
	column = in_column
	horizontal_scroll_mode = SCROLL_MODE_DISABLED
	custom_minimum_size = Vector2(width, 0)
	scroll_deadzone = 12
	var pad := MarginContainer.new()  # room between the rows and the scroll bar
	pad.size_flags_horizontal = SIZE_EXPAND_FILL
	pad.mouse_filter = MOUSE_FILTER_PASS
	pad.add_theme_constant_override("margin_right", 8)
	add_child(pad)
	rows = VBoxContainer.new()
	rows.mouse_filter = MOUSE_FILTER_PASS
	rows.add_theme_constant_override("separation", gap)
	pad.add_child(rows)
	var bar := get_v_scroll_bar()
	for s in [["scroll", Color(0.14, 0.11, 0.08)], ["grabber", Color(0.62, 0.5, 0.28)],
			["grabber_highlight", Color(0.75, 0.61, 0.35)], ["grabber_pressed", Color(0.85, 0.7, 0.4)]]:
		var sb := StyleBoxFlat.new()
		sb.bg_color = s[1]
		sb.set_corner_radius_all(4)
		sb.content_margin_left = 5.0 if touch else 4.0
		sb.content_margin_right = sb.content_margin_left
		bar.add_theme_stylebox_override(s[0], sb)


func _ready() -> void:
	_let_swipes_through(rows)
	_fit()


## Controls that keep their touches to themselves would block a swipe started on them.
func _let_swipes_through(c: Node) -> void:
	for k in c.get_children():
		if k is Control and k.mouse_filter == MOUSE_FILTER_STOP:
			k.mouse_filter = MOUSE_FILTER_PASS
		_let_swipes_through(k)


func _process(dt: float) -> void:
	_fit()
	if scroll_vertical != _last or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
		_last = scroll_vertical
		_still = 0.0
		_show_cut_row(true)
		if _snap != null and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
			_snap.kill()
			_snap = null
		return
	_still += dt
	if _still > 0.1 and (_snap == null or not _snap.is_running()):
		var to := _nearest_row()
		if to != scroll_vertical:
			_snap = create_tween()
			_snap.tween_property(self, "scroll_vertical", to, 0.12).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
		else:
			_show_cut_row(false)


## Rows of different heights can leave the bottom one cut in half: hide it while the list is still.
func _show_cut_row(on: bool) -> void:
	for r in rows.get_children():
		var cut: bool = r.position.y + r.size.y > scroll_vertical + size.y + 1.0 and r.position.y < scroll_vertical + size.y
		r.modulate.a = 0.0 if cut and not on else 1.0


func _nearest_row() -> int:
	var end := maxi(int(rows.size.y - size.y), 0)
	var best := end
	for r in rows.get_children():
		var y := int(r.position.y)
		if y <= end and absi(y - scroll_vertical) < absi(best - scroll_vertical):
			best = y
	return best


func _fit() -> void:
	var fixed := column.get_combined_minimum_size().y - custom_minimum_size.y
	var room := maxf(get_viewport_rect().size.y - 2.0 * EDGE - FRAME - fixed, 60.0)
	var h := rows.get_combined_minimum_size().y
	if h > room:
		h = room
		for r in rows.get_children():
			if r.position.y + r.size.y <= room and r.size.y > 0.0:
				h = r.position.y + r.size.y
	if absf(h - custom_minimum_size.y) > 0.5:
		custom_minimum_size.y = h
