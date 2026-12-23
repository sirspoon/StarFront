class_name StrikePath
extends RefCounted
## The path a strike follows across the map: points evenly spaced along it, so anywhere on it can be
## found by its distance from the start. A straight one is just its two ends. Also cuts the strips
## the molten scar is drawn on, bent along it.

const STEP := 10.0       # map units between the points of a curved path, about
const DRAWN_STEP := 6.0  # the drawn track is evened out at this spacing before smoothing
const SMOOTHING := 14    # rounds of it: takes the shake out of a finger and rounds off sharp corners
const NEARLY := 0.03     # a track that strays less than this share of its length from straight is meant straight

var points: PackedVector2Array
var step: float    # between the points
var length: float


func _init(evenly: PackedVector2Array) -> void:
	points = evenly
	length = _measure(points)
	step = length / (points.size() - 1)


## The path along a drawn track, no longer than longest. Unless bends, straight from its first point to its last.
static func from_track(track: PackedVector2Array, longest: float, bends: bool) -> StrikePath:
	var a := track[0]
	var b := track[track.size() - 1]
	if _measure(track) < 12.0:
		return StrikePath.new([a, a + Vector2(24.0, 0)])  # (a tap: everything close together on the spot)
	if bends:
		var p := _evenly(track, DRAWN_STEP, INF)
		for i in SMOOTHING:
			var q := p.duplicate()
			for j in range(1, p.size() - 1):
				q[j] = (p[j - 1] + p[j] * 2.0 + p[j + 1]) * 0.25
			p = q
		p = _evenly(p, STEP, longest)
		b = p[p.size() - 1]
		var stray := 0.0
		for q in p:
			stray = maxf(stray, Geometry2D.get_closest_point_to_segment(q, a, b).distance_to(q))
		if stray > maxf(4.0, _measure(p) * NEARLY):
			return StrikePath.new(p)
	if a.distance_to(b) < 12.0:
		return StrikePath.new([a, a + Vector2(24.0, 0)])
	return StrikePath.new([a, a + (b - a).limit_length(longest)])


static func _measure(p: PackedVector2Array) -> float:
	var sum := 0.0
	for i in range(1, p.size()):
		sum += p[i - 1].distance_to(p[i])
	return sum


## The same track, cut off at longest, with its points evenly spaced, about gap apart.
static func _evenly(p: PackedVector2Array, gap: float, longest: float) -> PackedVector2Array:
	var total := minf(_measure(p), longest)
	var n := maxi(1, roundi(total / gap))
	var out := PackedVector2Array([p[0]])
	var gone := 0.0  # along p, up to its point i - 1
	var i := 1
	for k in range(1, n + 1):
		var want := total * k / n
		while i < p.size() - 1 and gone + p[i - 1].distance_to(p[i]) < want:
			gone += p[i - 1].distance_to(p[i])
			i += 1
		var part := p[i - 1].distance_to(p[i])
		out.append(p[i - 1].lerp(p[i], clampf((want - gone) / part, 0.0, 1.0) if part > 0.0 else 1.0))
	return out


func at(s: float) -> Vector2:
	var f := clampf(s / step, 0.0, points.size() - 1)
	var i := mini(int(f), points.size() - 2)
	return points[i].lerp(points[i + 1], f - i)


## Which way it's heading there.
func heading(s: float) -> Vector2:
	var f := clampf(s / step, 0.0, points.size() - 1)
	var i := mini(int(f), points.size() - 2)
	return _heading_at(i).lerp(_heading_at(i + 1), f - i).normalized()


func _heading_at(i: int) -> Vector2:
	return (points[mini(i + 1, points.size() - 1)] - points[maxi(i - 1, 0)]).normalized()


## Its corners between two distances along it, those two places included.
func stretch(from: float, to: float) -> PackedVector2Array:
	var out := PackedVector2Array([at(from)])
	for i in range(int(from / step) + 1, points.size()):
		if i * step >= to - 0.01:
			break
		out.append(points[i])
	out.append(at(to))
	return out


func bounds(to: float) -> Rect2:
	var r := Rect2(points[0], Vector2.ZERO)
	for p in stretch(0.0, to):
		r = r.expand(p)
	return r


func draw_on(ci: CanvasItem, col: Color, width: float) -> void:
	ci.draw_polyline(points, col, width)


func draw_dashed_on(ci: CanvasItem, col: Color, width: float, dash: float) -> void:
	var s := 0.0
	while s < length:
		ci.draw_polyline(stretch(s, minf(s + dash, length)), col, width)
		s += dash * 2.0


## A strip along the path from its start to `to`, reaching `half` to each side and running on straight
## as far past each end: its corners, how far along (from the strip's start) and across (0 to 1)
## each lies, which way the path heads there, and its triangles. On the inside of a tight bend
## it only reaches the bend's middle, so that it doesn't fold over itself.
func strip(to: float, half: float) -> Dictionary:
	var where := PackedFloat32Array([0.0])
	for i in range(1, points.size()):
		if i * step >= to - 0.01:
			break
		where.append(i * step)
	if to > 0.0:
		where.append(to)
	var spots: Array = []  # [the point on the path, its heading, how far along, reach left, reach right]
	for s in where:
		var room := [half, half]
		var i := roundi(s / step)
		if i > 0 and i < points.size() - 1:
			var turn := (points[i] - points[i - 1]).angle_to(points[i + 1] - points[i])
			if absf(turn) > 0.001:
				var inside := 1 if turn > 0.0 else 0
				room[inside] = minf(half, step / absf(turn) * 0.95)
		spots.append([at(s), heading(s), half + s, room[0], room[1]])
	var first: Array = spots[0]
	var last: Array = spots[-1]
	spots.push_front([first[0] - first[1] * half, first[1], 0.0, half, half])
	spots.append([last[0] + last[1] * half, last[1], to + half * 2.0, half, half])
	var out := {"points": PackedVector2Array(), "uvs": PackedVector2Array(), "headings": PackedVector2Array(), "triangles": PackedInt32Array()}
	for p in spots:
		var side: Vector2 = p[1].orthogonal()  # (to the left, as the map is drawn)
		var n: int = out.points.size()
		out.points.append_array([p[0] + side * p[3], p[0] - side * p[4]])
		out.uvs.append_array([Vector2(p[2], 0.5 - 0.5 * p[3] / half), Vector2(p[2], 0.5 + 0.5 * p[4] / half)])
		out.headings.append_array([p[1], p[1]])
		if n > 0:
			out.triangles.append_array([n - 2, n - 1, n, n - 1, n + 1, n])
	return out
