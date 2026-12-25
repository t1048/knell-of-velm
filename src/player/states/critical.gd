extends PlayerState
## 致命の一撃と背後攻撃（combat.md 7 章）。始まりから終わりまで攻撃を受けない（Player._is_untouchable）。
## 自分の動きだけを進める。刺さる・抜ける・倒れるは受けた側が決めるので、相手が途中で消えても最後まで進んで終わる。
## params: target … ActorBase。stage … CriticalStage。

const TIME_EPSILON := 0.0001
const BLEND := 0.1

var _stage: CriticalStage
var _length: float = 0.0
var _cancel_at: float = 0.0
var _mask: int = 0


func enter(_from: StringName, params: Dictionary) -> void:
	_stage = params["stage"]
	var target := params["target"] as ActorBase
	var clip := &"crit_front" if _stage.kind == Defs.CriticalKind.FRONT else &"crit_back"
	_length = player.get_looks().get_length(clip)
	var quick := target is EnemyBase and not (target as EnemyBase).breaks_for_critical()
	_cancel_at = DataDB.get_player().critical_mob_cancel if quick else _length
	player.get_looks().play_once(clip, BLEND)
	_mask = player.collision_mask
	player.collision_mask &= ~CriticalStage.ACTOR_MASK  # ほかの敵に押されて、間合いがずれないように
	target.begin_critical(player, _stage.kind,
			player.get_combat().get_critical_damage(_stage.kind))
	_show_closeup(_stage.axis)


func exit(_to: StringName) -> void:
	player.collision_mask = _mask
	_show_closeup(Vector3.ZERO)


func decide() -> void:
	if player.try_dodge() or player.try_parry() or player.try_attack() or player.try_art():
		return
	if player.get_wish() != Vector3.ZERO or player.get_anim().get_time() >= _length - TIME_EPSILON:
		machine.request(Player.MOVE)


func allows(_to: StringName) -> bool:
	return player.get_anim().get_time() >= _cancel_at - TIME_EPSILON


func physics_update(delta: float) -> void:
	player.get_motor().push(_stage.guide(player, player.get_anim().get_time(), delta), delta)


func _show_closeup(axis: Vector3) -> void:
	var camera := Game.get_camera()
	if camera != null:
		camera.set_closeup(axis)
