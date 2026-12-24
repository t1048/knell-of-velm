class_name PlayerArts
extends Node
## 主人公の鐘技: 共鳴ゲージの増減、響撃の波、清鐘の残り時間（combat.md 3・9 章）。Player の子。
## 動きと、いつ何へ移れるかは states/bell_art.gd。ゲージは技が効いた瞬間に減るので、その前に止められたら減らない（澄み水と同じ）。
## ゲージと清鐘は保存しない。復帰・灯鐘の移動・続きから・休息では、ゲージが満ちて清鐘は終わる。歩いて区域を移っても変わらない。

const WAVE_GLOW := 2.4  ## 響撃の波の明るさ。前へ離れていくので、明るい床でも見えるように強くする
const WAVE_LINGER := 0.4  ## 届いた端に、波の線が残る秒。どこまで届くかを読ませる
const RISE := 0.35  ## 清鐘の光が満ちる秒
const FALL := 0.5  ## 切れるときに消える秒
const BLINK := 0.5  ## 切れる前に明滅する 1 回の秒
const BLINK_LOW := 0.25  ## その間のいちばん暗い所
const CHIME := Vector4(2.4, 5.0, 0.3, 0.5)  ## 清鐘が響いた瞬間の、当たらない輪: 半径・速さ・高さ・幅
const END_SOUND := &"art_clear_end"

var _player: Player
var _gauge: float = 0.0
var _art: BellArtData  ## 今鳴らしている技。鳴らしていなければ null
var _move: MoveData
var _clear: BellArtData  ## 効いている強化。無ければ null
var _left: float = 0.0
var _glow: float = 0.0  ## 体と剣の光 0〜1
var _art_moves: Array[StringName] = []

@onready var _growth := DataDB.get_growth()


func setup(player: Player) -> void:
	_player = player
	_gauge = _growth.resonance_max
	for id: StringName in DataDB.get_ids(&"art"):
		_art_moves.append(DataDB.get_art(id).move)
	player.get_anim().active_started.connect(_on_active_started)
	Events.hit_landed.connect(_on_hit_landed)
	Events.critical_landed.connect(_on_critical_landed)


func _exit_tree() -> void:
	end_clear()


## ゲージを満たし、清鐘を終える。復帰・灯鐘の移動・休息。
func renew() -> void:
	end_clear()
	_glow = 0.0
	_player.get_looks().set_aura(0.0)
	_set_gauge(_growth.resonance_max)


## 物理の刻みごとに 1 回。命中の停止・会話・休息の間は、清鐘の残りを減らさない。
func tick(delta: float) -> void:
	if _player.get_input().take_art_next():
		_switch()
	if _clear != null and Game.get_mode() == Game.Mode.PLAYING:
		_left -= delta
		if _left <= 0.0:
			end_clear()
			AudioManager.play_sfx_at(END_SOUND, _player.get_lock_point())
	_update_glow(delta)


# --- 共鳴ゲージ ---

func get_gauge() -> float:
	return _gauge


func add(amount: float) -> void:
	_set_gauge(_gauge + amount)


func _set_gauge(value: float) -> void:
	var next := clampf(value, 0.0, _growth.resonance_max)
	if next != _gauge:
		_gauge = next
		_player.resonance_changed.emit(_gauge, _growth.resonance_max)


## 斬る・受け流すで増える。盾で防がれた・避けられた攻撃と、鐘技そのものでは増えない。
func _on_hit_landed(hit: HitData, result: HitResult) -> void:
	if result.outcome == Defs.Outcome.PARRIED:
		if result.target == _player:
			_gain(_growth.resonance_parry)
	elif result.outcome in [Defs.Outcome.HIT, Defs.Outcome.KILLED] and is_instance_valid(hit.attacker) \
			and hit.attacker == _player and not _art_moves.has(hit.move_id):
		_gain(_growth.resonance_light if hit.weight == Defs.HitWeight.LIGHT else _growth.resonance_heavy)


func _on_critical_landed(attacker: ActorBase, _target: ActorBase, _kind: Defs.CriticalKind) -> void:
	if attacker == _player:
		_gain(_growth.resonance_critical)


func _gain(base: float) -> void:
	add(base * GameState.get_resonance_gain())


# --- 鳴らす ---

func can_ring() -> bool:
	return _gauge >= DataDB.get_art(GameState.get_current_art()).cost


## 今の鐘技を始める。その技の時刻を返す。
func begin() -> MoveData:
	_art = DataDB.get_art(GameState.get_current_art())
	_move = DataDB.get_move(_player.actor_id, _art.move)
	return _move


## 鐘技の状態を抜けるとき。効く前に止められたときも通る。
func finish() -> void:
	_art = null


## 向きを寄せる距離 m。攻撃しない技は 0。
func get_reach() -> float:
	return _art.range if _art != null else 0.0


## 効く瞬間。
func _on_active_started(_index: int) -> void:
	if _art == null:
		return
	_set_gauge(_gauge - _art.cost)
	if _art.power > 0.0:
		_send_wave()
	if _art.duration > 0.0:
		_start_clear()
	_player.art_rung.emit(_art.id)


func _send_wave() -> void:
	var hit := HitData.new()
	hit.attacker = _player
	hit.move_id = _move.id
	hit.damage = GameState.get_art_power(_art.id)
	hit.damage_type = _move.damage_type
	hit.poise_damage = _move.poise
	hit.guard_stamina = _move.guard_stamina
	hit.weight = _move.weight
	hit.guardable = _move.is_guardable(0)
	hit.parryable = _move.is_parryable(0)
	hit.evadable = _move.evadable
	hit.hit_stop = _move.hit_stop
	var wave := add_ring()
	wave.arc = _art.angle
	wave.glow = WAVE_GLOW
	wave.linger = WAVE_LINGER
	wave.start(hit, _art.range, _art.speed, _art.height, _art.thickness)


## 主人公の足もとから、前を向けて置く。武器の波（PlayerCombat）も使う。主人公が動いても、輪は鳴らした所から広がる。
func add_ring() -> RingWave:
	var ring := RingWave.new()
	_player.get_parent().add_child(ring)
	ring.global_transform = Transform3D(Basis.looking_at(_player.get_facing()), _player.global_position)
	return ring


# --- 清鐘 ---

## 効いている間に鳴らし直すと、残りが満ちる。
func _start_clear() -> void:
	_clear = _art
	_left = _art.duration
	AudioManager.set_hit_chime(true)
	add_ring().start(null, CHIME.x, CHIME.y, CHIME.z, CHIME.w)


## 音を出さずに終える。光は _update_glow が消す。
func end_clear() -> void:
	if _clear != null:
		_clear = null
		_left = 0.0
		AudioManager.set_hit_chime(false)


func get_clear_left() -> float:
	return _left


## 武器の攻撃力に掛ける（致命も含む。鐘技の威力には掛けない）。
func get_attack_mult() -> float:
	return _clear.attack_mult if _clear != null else 1.0


func get_regen_mult() -> float:
	return _clear.stamina_regen_mult if _clear != null else 1.0


## 切れる前の数秒は、光が明滅する。
func _update_glow(delta: float) -> void:
	if _clear == null and _glow == 0.0:
		return
	_glow = move_toward(_glow, 1.0 if _clear != null else 0.0, delta / (RISE if _clear != null else FALL))
	var level := _glow
	if _clear != null and _left < _clear.warn_time:
		level *= lerpf(BLINK_LOW, 1.0, 0.5 + 0.5 * cos((_clear.warn_time - _left) / BLINK * TAU))
	_player.get_looks().set_aura(level)


# --- 切り替え ---

## 次の鐘技へ。動きは無いので、いつでも替えられる（鳴らし始めた技は変わらない）。1 つしか持っていなければ、できないと知らせるだけ。
func _switch() -> void:
	if not _player.is_alive():
		return
	var owned := GameState.get_owned_arts()
	if owned.size() < 2:
		_player.action_denied.emit(&"art")
		return
	GameState.set_current_art(owned[(owned.find(GameState.get_current_art()) + 1) % owned.size()])
