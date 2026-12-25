extends EnemyState
## 体幹が崩れた、または受け流された。受け流しと鐘割り・ボスの崩れは stagger_time の間だけ正面の致命を受ける。
## 雑魚（break_time >= 0）の体幹崩れは、短い大よろけだけで致命を受けない。終わると体幹が全快する。
## params: hit … HitData（崩れ）、by … 受け流した相手。どちらか 1 つ。

const REACH_MARGIN := 0.1  ## 押された後も、致命の届く距離より、これだけ内側に残る m

var _time: float = 0.0
var _duration: float = 0.0
var _allows_critical: bool = true
var _break_bonus: bool = false


func enter(_from: StringName, params: Dictionary) -> void:
	_time = 0.0
	enemy.get_anim().play_clip(&"stagger", 0.08)
	if params.has("hit"):
		var hit: HitData = params["hit"]
		_allows_critical = data.break_time < 0.0
		_break_bonus = not _allows_critical and hit.weight != Defs.HitWeight.LIGHT
		_duration = data.stagger_time if _allows_critical else data.break_time
		if _allows_critical:
			_push(hit.direction, tuning.push_heavy, hit.attacker if is_instance_valid(hit.attacker) else null)
		else:
			motor.start_shove(hit.direction, tuning.push_heavy)
	else:
		_allows_critical = true
		_break_bonus = false
		_duration = data.stagger_time
		_push(-enemy.get_facing(), tuning.push_light, params.get("by"))


## 致命の届く所にいた相手からは、届く所までしか押されない（その場の軽攻撃が致命になる）。
func _push(way: Vector3, push: Vector2, by: ActorBase) -> void:
	if by != null:
		push.x = motor.get_push_room(by.global_position, way, push.x, data.critical_range, REACH_MARGIN)
	motor.start_shove(way, push)


func exit(_to: StringName) -> void:
	enemy.get_poise().restore_full()


func decide() -> void:
	if _time >= _duration - TIME_EPSILON:
		resume()


func physics_update(delta: float) -> void:
	_time += delta
	motor.shove(delta)


func uses_gait() -> bool:
	return false


func resists_hurt() -> bool:
	return true


func accepts_front_critical() -> bool:
	return _allows_critical


func has_break_bonus() -> bool:
	return _break_bonus
