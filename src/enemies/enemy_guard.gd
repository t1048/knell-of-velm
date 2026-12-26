class_name EnemyGuard
extends Node
## 敵の盾（combat.md 12 章「盾」）。EnemyBase の子。guard_chance が 0 の敵では何もしない。
## 正面の軽攻撃だけを防ぐ。重い攻撃・響撃・横・背後は通る。
## 防ぐかどうかは相手の振り始めに 1 回だけ決め、防がないなら盾が開くのを見せる（当たってから理由なく結果が変わらない）。

const READY := &"guard_idle"
const OPEN := &"stagger"  ## 盾が戸のように開く、始めの部分だけを上半身に重ねる
const OPEN_TIME := 0.55  ## 開いたままの秒。軽攻撃の振り始めから、判定の終わりまで
const WATCH_RANGE := 3.0  ## これより遠い振りは見ない m
const WATCH_ANGLE := 60.0  ## 相手がこの角度より外を向いていれば、自分への振りではない 度

var _enemy: EnemyBase
var _shield: ShieldData  ## 盾を持たなければ null
var _chance: float = 0.0
var _decided: bool = false  ## 今の振りに、もう答えを決めたか
var _open: float = 0.0  ## 盾が開いている残り 秒
var _swing: float = INF  ## 相手の技の時計。戻れば次の振り
var _shown: StringName


func setup(enemy: EnemyBase) -> void:
	_enemy = enemy


## 種類の値を読み直し、構えを解く。
func reset() -> void:
	var data := _enemy.get_enemy_data()
	_chance = data.guard_chance
	_shield = null
	if _chance > 0.0:
		_shield = ShieldData.new()
		_shield.cut_physical = 1.0
		_shield.cut_resonance = 1.0
		_shield.cut_fire = 1.0
		_shield.guard_angle = data.guard_angle
	_decided = false
	_open = 0.0
	_swing = INF
	_show(&"")


## 物理の刻みごとに、状態が動いた後に 1 回。
func tick(delta: float) -> void:
	if _shield == null:
		return
	_open = maxf(_open - delta, 0.0)
	_watch()
	var state := _enemy.get_current_state()
	if not state.can_guard() or state.must_guard():
		_open = 0.0
	if not state.can_guard():
		_show(&"")
	elif _open > 0.0:
		_show(OPEN)
	else:
		_show(READY if state.shows_guard() else &"")


## この攻撃を受ける盾。受けられなければ null。角度は ActorBase が見る。
func answer(hit: HitData) -> ShieldData:
	if _shield == null or hit.weight != Defs.HitWeight.LIGHT:
		return null
	if _enemy.get_state() == EnemyBase.ATTACK:
		return _shield if _enemy.get_combat().is_shielded() else null
	if not _enemy.get_current_state().can_guard():
		return null
	if _enemy.get_current_state().must_guard():
		return _shield
	if not _decided:
		_decide()  # 振り始めを見ていない攻撃
	return _shield if _open <= 0.0 else null


func _decide() -> void:
	_decided = true
	if randf() >= _chance:
		_open = OPEN_TIME


## 相手の軽攻撃の振り始めを見つける。
func _watch() -> void:
	var player := _enemy.get_target() as Player
	var move := player.get_combat().get_move() if player != null else null
	if move == null:
		_swing = INF
		_decided = false
		return
	var time := player.get_anim().get_time()
	if time < _swing:
		_decided = false
	_swing = time
	if _decided or move.weight != Defs.HitWeight.LIGHT or not _enemy.get_current_state().can_guard():
		return
	var gap := _enemy.global_position - player.global_position
	gap.y = 0.0
	# 横と背後からの振りは、盾では受けられない。開いて見せる必要もない。
	if gap.length() <= WATCH_RANGE and rad_to_deg(player.get_facing().angle_to(gap)) <= WATCH_ANGLE \
			and rad_to_deg(_enemy.get_facing().angle_to(-gap)) <= _shield.guard_angle:
		_decide()


func _show(clip: StringName) -> void:
	if clip == _shown:
		return
	_shown = clip
	_enemy.get_anim().set_upper_body(clip if clip != &"" else READY, 0.0 if clip == &"" else 1.0)
