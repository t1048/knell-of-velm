extends PlayerState
## 被弾のよろけ（combat.md 3・5 章）。どの強さになるかは PlayerDefense が決める。
## 続けて当てられても、必ず動ける時が来る:
##   軽 … 当て直されても、回避できる時刻は最初の 1 回から数える。
##   重 … 終わるまで、軽・重の攻撃では始めからやり直さない（ダメージだけ受ける）。
##   倒れ … 無敵が切れると同時に回避できる。
## params: kind … PlayerDefense.Stagger。hit … HitData。

const Stagger := PlayerDefense.Stagger
const CLIPS: Dictionary[Stagger, StringName] = {
	Stagger.LIGHT: &"hit_light", Stagger.HEAVY: &"hit_heavy", Stagger.DOWN: &"knockdown",
}
const TURN_TIME := 0.1  ## 攻撃の来た側へ向き直る秒
const TIME_EPSILON := 0.0001

var _kind := Stagger.LIGHT
var _time: float = 0.0
var _since: float = 0.0  ## よろけ続けている間の、最初の被弾からの秒
var _length: float = 0.0
var _face: Vector3  ## 向き直る向き。ZERO なら向きを変えない
var _turn_speed: float = 0.0


func enter(from: StringName, params: Dictionary) -> void:
	var hit: HitData = params["hit"]
	_kind = params["kind"]
	_time = 0.0
	if from != name:
		_since = 0.0
	_length = player.get_looks().get_length(CLIPS[_kind])
	player.get_looks().play_once(CLIPS[_kind], 0.05)
	var push := tuning.hurt_light_push
	if _kind == Stagger.HEAVY:
		push = tuning.hurt_heavy_push
	elif _kind == Stagger.DOWN:
		push = tuning.knockdown_push
	player.get_motor().start_shove(hit.direction, push)
	# 倒れは仰向けになるので、必ず攻撃の来た側へ向く。重は、背後から受けたときは向きを変えない。
	_face = -hit.direction
	if _kind == Stagger.LIGHT or _kind == Stagger.HEAVY and player.get_facing().dot(_face) < 0.0:
		_face = Vector3.ZERO
	_turn_speed = rad_to_deg(player.get_facing().angle_to(_face)) / TURN_TIME if _face != Vector3.ZERO else 0.0


func exit(to: StringName) -> void:
	# 体幹が尽きたよろけが終わったら、次の攻撃でまた崩れないように戻す。
	if _kind != Stagger.LIGHT and to != name:
		player.get_defense().recover_poise()


func decide() -> void:
	if player.try_dodge() or player.try_parry() or player.try_attack() or player.try_art():
		return
	machine.request(Player.MOVE)


func allows(to: StringName) -> bool:
	if to == Player.DODGE:
		if _kind == Stagger.LIGHT:
			return _since >= tuning.hurt_cancel_dodge - TIME_EPSILON
		if _kind == Stagger.DOWN:
			return _time >= tuning.knockdown_invuln - TIME_EPSILON
	return _time >= _length - TIME_EPSILON


func physics_update(delta: float) -> void:
	_time += delta
	_since += delta
	player.turn_toward(_face, _turn_speed, delta)
	player.get_motor().shove(delta)


func is_invulnerable() -> bool:
	return _kind == Stagger.DOWN and _time <= tuning.knockdown_invuln + TIME_EPSILON


func resists(kind: PlayerDefense.Stagger) -> bool:
	return _kind != Stagger.LIGHT and kind != Stagger.DOWN
