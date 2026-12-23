class_name BattleRecord
extends RefCounted
## What each unit did in the battle, for the summary at the end (BattleSummary). Every wound, death
## and hull point lost is reported here with who caused it. Only harm to the enemy counts for a
## unit; men and vehicles of its own side it hit by mistake are kept apart. It only counts:
## nothing in the fight depends on it.

var units := {}                    # Squad -> tally
var support := [_tally(), _tally()]  # each side's strikes from above
var strike := -1                   # the side whose strike (or its molten ground) is doing the harm just now, or -1
var stray := [0, 0]                # men and vehicles of each side lost to nobody in particular (burning bushes and so on)


static func _tally() -> Dictionary:
	return {"men": 0, "vehicles": 0, "damage": 0.0, "own": 0, "held": 0.0}


func of(sq: Squad) -> Dictionary:
	if not units.has(sq):
		units[sq] = _tally()
	return units[sq]


## Who gets the credit: the unit of the man who did it, a side's support, or nobody ({}).
func _credit(from: Soldier) -> Dictionary:
	if from != null:
		return of(from.squad)
	return support[strike] if strike >= 0 else {}


func _by_enemy(victim: Soldier, from: Soldier) -> bool:
	return (from.team if from != null else strike) != victim.team


## Wounds or hull points really taken off the victim (no more than there were left).
func harm(victim: Soldier, amount: float, from: Soldier) -> void:
	var t := _credit(from)
	if not t.is_empty() and _by_enemy(victim, from):
		t.damage += amount


func killed(victim: Soldier, from: Soldier) -> void:
	var t := _credit(from)
	if t.is_empty():
		stray[victim.team] += 1
	elif not _by_enemy(victim, from):
		t.own += 1
	else:
		t["vehicles" if victim.is_vehicle else "men"] += 1


## These units had men on the objective for the last dt seconds.
func held(squads: Dictionary, dt: float) -> void:
	for sq in squads:
		of(sq).held += dt


## How a unit came out of it: how many are left (men in a carrier too), dead and fled.
static func fate(sq: Squad) -> Dictionary:
	var f := {"left": 0, "dead": 0, "fled": 0}
	for m in sq.members:
		f["dead" if m.state == Soldier.State.DEAD else ("fled" if m.state == Soldier.State.FLED else "left")] += 1
	return f


## Test aid: a line for every unit, and a check that every loss is accounted for.
func report(squads: Array) -> void:
	var dead := [0, 0]
	var claimed := [stray[0], stray[1]]
	for sq in squads:
		var t := of(sq)
		var f := fate(sq)
		dead[sq.team] += f.dead
		claimed[sq.team] += t.own
		claimed[1 - sq.team] += t.men + t.vehicles
		print("UNIT %d %s: men=%d vehicles=%d damage=%.1f own=%d held=%ds left=%d dead=%d fled=%d" % [
				sq.team, sq.name, t.men, t.vehicles, t.damage, t.own, int(t.held), f.left, f.dead, f.fled])
	for team in 2:
		var t: Dictionary = support[team]
		claimed[team] += t.own
		claimed[1 - team] += t.men + t.vehicles
		print("UNIT %d support: men=%d vehicles=%d damage=%.1f own=%d" % [team, t.men, t.vehicles, t.damage, t.own])
	print("UNITSUM dead=%s accounted for=%s (nobody's: %s)%s" % [dead, claimed, stray, "" if dead == claimed else " MISMATCH"])
