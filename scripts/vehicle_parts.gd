class_name VehicleParts
extends RefCounted
## The pieces of a giant that can be broken one at a time: tracks, turret, side guns (the "parts"
## list in GameData.VEHICLES). A hit from the front, side or rear lands on one of them or on the hull,
## and only has to beat that part's armour. What stops working without a part is the vehicle's business.

const TO_HULL := 0.5  # the share of a part's damage the hull takes as well

var parts: Array = []  # the GameData entries, each with its hull points left (hp), and max


func _init(defs: Array) -> void:
	for d in defs:
		var p: Dictionary = d.duplicate()
		p.max = float(p.hp)
		p.hp = float(p.hp)
		parts.append(p)


func named(id: String) -> Dictionary:
	for p in parts:
		if p.id == id:
			return p
	return {}


func broken(id: String) -> bool:
	var p := named(id)
	return not p.is_empty() and p.hp <= 0.0


## Is anything that does this job broken?
func lost(job: String) -> bool:
	return parts.any(func(p): return p.does == job and p.hp <= 0.0)


## How much is left of the worst part that does this job, 0 to 1.
func worst(job: String) -> float:
	var w := 1.0
	for p in parts:
		if p.does == job:
			w = minf(w, p.hp / p.max)
	return w


## The thinnest armour anywhere on it that's still worth shooting at.
func thinnest(hull: int) -> int:
	var a := hull
	for p in parts:
		if p.hp > 0.0:
			a = mini(a, int(p.armour))
	return a


## What a shot from this way (in the vehicle's own frame) lands on: a part, or {} for the hull. (A
## part that's already broken is no protection: the shot goes through to the hull.)
func struck(from: Vector2) -> Dictionary:
	var a := absf(from.angle())
	var face := 0 if a < PI * 0.25 else (2 if a > PI * 0.75 else 1)
	var roll := randf()
	for p in parts:
		var c: float = p.chance[face]
		if face == 1 and p.has("side") and signf(from.y) != float(p.side):
			continue  # it's on the far side
		if roll < c:
			return p if p.hp > 0.0 else {}
		roll -= c
	return {}


## Damage to a part. Returns true if that has just broken it.
func hurt(p: Dictionary, dmg: float) -> bool:
	var was: float = p.hp
	p.hp = maxf(0.0, was - dmg)
	return was > 0.0 and p.hp <= 0.0
