extends EnemyState
## 致命を受けている（combat.md 7 章）。始まりから終わりまで、ほかの攻撃を受けない（EnemyBase._is_untouchable）。
## 刺さり切る時刻に体力が減り、抜ける時刻に、尽きていれば倒れる。耐えたら、最後まで崩れてから down へ移る。
## params: attacker … ActorBase。kind … Defs.CriticalKind。damage … 相手の軽減の前。stage … CriticalStage。

enum Step { WAITING, STABBED, RELEASED }

const BLEND := 0.1

var _attacker: ActorBase
var _kind: Defs.CriticalKind
var _damage: float = 0.0
var _stage: CriticalStage
var _step := Step.WAITING
var _length: float = 0.0

@onready var _times := DataDB.get_player()


func enter(_from: StringName, params: Dictionary) -> void:
	_attacker = params["attacker"]
	_kind = params["kind"]
	_damage = params["damage"]
	_stage = params["stage"]
	_step = Step.WAITING
	var clip := &"crit_victim_front" if _kind == Defs.CriticalKind.FRONT else &"crit_victim_back"
	_length = looks.get_length(clip)
	enemy.get_anim().play_clip(clip, BLEND)
	enemy.collision_mask &= ~CriticalStage.ACTOR_MASK
	brain.drop_turn()


func exit(to: StringName) -> void:
	_attacker = null
	if to != EnemyBase.DEATH:  # 倒れた体の当たりは EnemyBase が決める
		enemy.restore_collision()
		enemy.get_poise().restore_full()


func decide() -> void:
	var time := enemy.get_anim().get_time() + TIME_EPSILON
	var held := is_instance_valid(_attacker) and _attacker.is_in_critical()
	if _step == Step.WAITING:
		if not held:
			resume()  # 刺さる前に相手が消えた
		elif time >= _times.critical_hit_time:
			_step = Step.STABBED
			enemy.take_critical(_attacker, _kind, _damage)
	elif _step == Step.STABBED:
		if time >= _times.critical_pull_time:
			_step = Step.RELEASED
			enemy.release_critical(_attacker if held else null, _kind)
	elif time >= _length:
		if looks.has_clip(&"rise") or looks.has_clip(&"wake"):
			machine.force(EnemyBase.DOWN)
		else:
			resume()  # 倒れない敵（鐘割りとボス）は、クリップの終わりで立ち直っている


func physics_update(delta: float) -> void:
	motor.glide(_stage.guide(enemy, enemy.get_anim().get_time(), delta), delta)


func uses_gait() -> bool:
	return false


func resists_hurt() -> bool:
	return true
