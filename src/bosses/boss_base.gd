class_name BossBase
extends EnemyBase
## ボスの基礎（architecture.md 5.3、combat.md 14 章）。シーンは src/bosses/boss.tscn を継ぐ。足し方は src/bosses/README.md。
## 通常敵と違うのは: 戦いの始めと終わりを BossArena が決める・ひるまない・受け流しは体幹が減るだけ・段階が変わる・場の外へ出ない。
## 固有の技は src/bosses/<ID>/<ID>_moves.gd。段階・重み・待ち時間・演出は data/bosses.json。

signal phase_changed(phase: int)
signal act_finished  ## 演出の動き（登場・段階の変わり目）が終わりの姿勢まで来た

enum Progress { WAITING, INTRO, FIGHT, LOST, DEAD }

const WAIT := &"wait"  ## 戦いの前。登場の始まりの姿か、構えで待つ
const ACT := &"act"  ## 演出の動き。攻撃を受けない
const REEL := &"reel"  ## 物に激しくぶつかった後のよろけ。使うボスだけが、シーンに状態を足す（states/boss_reel.gd）
const BOSS := &"boss"
const SHOT_GROUP := &"boss_shot"  ## ボスが撃った物（弾・輪・波）。撃破と変わり目で消える
const CHEST_BELL := &"chest_bell"
const CUE_PARRY := &"cue_parry"
const PARRY_LEAD := 0.30  ## 受け流せる判定の、この秒前に合図を鳴らす
const FLASH_LINGER := 0.1  ## 弾や輪を出すだけの判定でも、武器の光をこれだけ残す 秒
const AFTER_BREAK := 0.6  ## 崩れと致命から立ち直って、次の技まで 秒
const EDGE := 1.0  ## 体力がこれ以下なら、次の段階へ移る（尽きる手前で止めてある）

var vanish_time: float = 2.2  ## 倒した後、体が薄れて消えるまで 秒（BossArena）
var vanish_sink: float = 0.35  ## 消える間に沈む m

var _progress := Progress.WAITING
var _phase: int = 1
var _known: bool = false  ## 登場を見せ終えた。待つ姿が構えになる
var _center: Vector3
var _reach: float = INF  ## 場の中心から、体の中心が行ける距離 m
var _source: BossData  ## 書き替える前の値
var _light: Vector3  ## 防げない判定の合図。x = 光り始め、y = 判定の始まり、z = 終わり。z が 0 なら無い
var _lit: bool = false
var _cues: Array[float] = []  ## 今の技の、受け流しの合図を鳴らす時刻

@onready var _glow := get_node_or_null(^"Glow") as BossGlow


func _init() -> void:
	_data = BossData.new()


func _ready() -> void:
	super()
	add_to_group(BOSS)
	remove_from_group(LOCKABLE)
	if _glow != null:
		_glow.setup(get_anim())


func _physics_process(delta: float) -> void:
	super(delta)
	if is_frozen():
		return
	_signal_attack()
	_keep_inside()


func _think(delta: float) -> void:
	if _progress == Progress.FIGHT and _should_advance():
		_advance()
	super(delta)


func _find_data() -> EnemyData:
	return DataDB.get_boss(actor_id)


## 段階が変わると速さや技を書き替えるので、自分の写しを持つ。
func setup(data: EnemyData, region: RegionData) -> void:
	_source = data as BossData
	super(_source.copy() if _source != null else data, region)


func reset_to_spawn() -> void:
	_progress = Progress.WAITING
	remove_from_group(LOCKABLE)
	_light = Vector3.ZERO
	_lit = false
	_cues.clear()
	if _glow != null:
		_glow.reset()  # 遠ければすぐ処理が止まるので、待たずに消す
	clear_shots()
	_phase = 1
	if _source != null and not _source.phases.is_empty():
		_data = _source.copy()
		_apply(_source.phases[0])
	super()


func get_rest_state() -> StringName:
	return WAIT


# --- BossArena が呼ぶ ---

## 戦う場所。体はこの円から出ない。
func set_bounds(center: Vector3, radius: float) -> void:
	_center = center
	_reach = radius - _get_body_radius()


## 登場を見せ終えたか。true なら、始めから構えて待つ。
func set_known(known: bool) -> void:
	_known = known
	if get_state() == WAIT:
		_machine.force(WAIT)


func is_known() -> bool:
	return _known


## 登場の動き。終わりの姿勢で待つので、続けて start_fight を呼ぶ。
func begin_intro(clip: StringName) -> void:
	set_resting(false)
	_progress = Progress.INTRO
	_machine.force(ACT, {"clip": clip, "blend": 0.0, "wait": true})


## 戦いを始める。登場は BossArena が先に流す。
func start_fight(player: Player) -> void:
	set_resting(false)
	_progress = Progress.FIGHT
	_known = true
	add_to_group(LOCKABLE)
	(_brain as BossBrain).engage(player)
	_machine.force(CHASE)


## 主人公が倒れた。今の技を振り終えたら、始めの場所へ歩いて戻る。体力などが戻るのは reset_to_spawn。
func abort_fight() -> void:
	if _progress == Progress.DEAD:
		return
	_progress = Progress.LOST
	set_target(null)
	if _state.can_leave():
		_machine.force(RETURN)


## 前に倒したボスを、倒れたままの姿で置く。残響も知らせも出さない。
func lie_dead() -> void:
	_progress = Progress.DEAD
	collision_layer = 0
	collision_mask = CORPSE_MASK
	_hurtbox.collision_layer = 0
	_health.setup(_health.get_maximum(), 0.0)
	_machine.force(DEATH)
	get_anim().hold_pose(&"death", INF)


## 演出の動きを途中でやめる（飛ばしたとき）。
func finish_act() -> void:
	if get_state() == ACT:
		(_state as BossActState).finish()


## 演出の合図のうち、そのボスだけの物（src/bosses/README.md）。固有のコードで上書きする。
func play_cue(cue_name: StringName, value: String) -> void:
	push_warning("%s: 知らない合図: %s %s" % [name, cue_name, value])


## 倒した後、体が薄れて消え始めた。消え方に足す物があれば上書きする。
func begin_vanish(_seconds: float) -> void:
	pass


## 技を選ぶときの重み。そのボスだけの事情（相手が物陰にいるなど）で変えるなら、固有のコードで上書きする。
func weigh_move(_id: StringName, weight: float) -> float:
	return weight


func is_fighting() -> bool:
	return _progress == Progress.FIGHT


## 撃った物を消す。
func clear_shots() -> void:
	for node: Node in get_tree().get_nodes_in_group(SHOT_GROUP):
		node.queue_free()


# --- 段階 ---

## 1 から数える。
func get_phase() -> int:
	return _phase


## setup に BossData 以外を渡していたら null。
func get_boss_data() -> BossData:
	return get_enemy_data() as BossData


func get_phase_data() -> BossPhaseData:
	return get_boss_data().phases[_phase - 1]


## 今の段階の始まりの体力に対する割合。
func get_health_ratio() -> float:
	return _health.get_current() / _health.get_maximum() if _health.get_maximum() > 0.0 else 0.0


## 次の段階。最後なら null。
func _get_next_phase() -> BossPhaseData:
	var phases := get_boss_data().phases
	return phases[_phase] if _phase < phases.size() else null


## 致命の間は待つ（刃が抜けるまで見せる）。体力の続きで始まる段階は、崩れとよろけの間も待つ（反撃の隙を奪わない）。
func _should_advance() -> bool:
	var next := _get_next_phase()
	if next == null or is_in_critical() or not is_alive():
		return false
	if _health.get_current() <= EDGE:
		return true
	return not next.has_own_health() and get_health_ratio() <= next.start_below and not is_staggered() and get_state() != REEL


func _advance() -> void:
	var next := _get_next_phase()
	_phase += 1
	_apply(next)
	if next.has_own_health():
		_health.setup(ceilf(next.health * _region.health_mult))
	if next.poise > 0.0:
		_poise.setup(next.poise, _data.poise_regen_delay, _data.poise_regen)
	(_brain as BossBrain).start_phase()
	if next.clip != &"":
		clear_shots()
		_machine.force(ACT, {"clip": next.clip, "blend": 0.25, "from": next.clip_from, "wait": false})
	phase_changed.emit(_phase)


## 段階の値を、自分の写しへ入れる。書いていない値は前のまま。
func _apply(phase: BossPhaseData) -> void:
	_data.moves = phase.moves
	_data.wait = phase.wait
	if phase.has_own_health():
		_data.health = phase.health
	if phase.poise > 0.0:
		_data.poise = phase.poise
	if phase.walk_speed > 0.0:
		_data.walk_speed = phase.walk_speed
	if phase.run_speed > 0.0:
		_data.run_speed = phase.run_speed
	if phase.turn_speed > 0.0:
		_data.turn_speed = phase.turn_speed
	if phase.keep_distance != Vector2.ZERO:
		_data.keep_distance = phase.keep_distance


# --- 命中 ---

func _is_untouchable() -> bool:
	return super() or _progress in [Progress.WAITING, Progress.INTRO] or get_state() == ACT


## この先に自分の体力を持つ段階があれば、尽きる手前で止める。続きは _should_advance が見る。
func _mitigate(hit: HitData) -> float:
	var amount := super(hit)
	for index: int in range(_phase, get_boss_data().phases.size()):
		if get_boss_data().phases[index].has_own_health():
			return minf(amount, maxf(_health.get_current() - EDGE, 0.0))
	return amount


## 受け流されても技は続き、その判定だけが止まる。体幹が減り、尽きれば崩れる。
func on_parried(by: ActorBase) -> void:
	end_hitboxes()
	if is_alive() and _poise.damage(_poise.get_maximum() * get_boss_data().parry_poise):
		_poise.set_armor(0.0)
		_machine.force(STAGGER, {"by": by})


## ひるまない。止まるのは体幹が尽きたときだけ。
func _on_hit_received(hit: HitData, result: HitResult) -> void:
	if result.outcome == Defs.Outcome.HIT and result.just_broken and _state.name != ACT:
		_machine.force(STAGGER, {"hit": hit})


## 崩れと致命から立ち直った直後は、すぐには攻めない。
func _on_transitioned(from: StringName, to: StringName) -> void:
	super(from, to)
	if from in [STAGGER, CRITICAL, REEL] and to != CRITICAL:
		_brain.delay_attack(AFTER_BREAK)


func _on_died(actor: ActorBase) -> void:
	_progress = Progress.DEAD
	remove_from_group(LOCKABLE)
	clear_shots()
	super(actor)


## 穴や、場の外へ落ちても死なない（戦いが、訳も分からず終わらない）。始めの場所へ戻す。
func kill() -> void:
	if not is_alive():
		return
	global_position = get_home().origin
	velocity = Vector3.ZERO
	_motor.reset()
	reset_physics_interpolation()


# --- 合図（防げない判定の光と音、受け流せる判定の音） ---

## 技の始まり。判定ごとの「防げる・受け流せる」から、合図の時刻を決める（data に書き忘れても消えない）。
func warn(move: MoveData) -> void:
	_light = Vector3.ZERO
	_cues.clear()
	for index: int in move.active.size():
		var span := move.active[index]
		if move.is_parryable(index):
			_cues.append(maxf(span.x - PARRY_LEAD, 0.0))
		if not move.is_guardable(index):
			if _light == Vector3.ZERO:
				_light = Vector3(move.active[index - 1].y if index > 0 else 0.0, span.x, 0.0)
			_light.z = maxf(span.y, span.x + FLASH_LINGER)


## 刻みごと。武器の光は、防げない判定が終わるか、技が止められるまで続く。
func _signal_attack() -> void:
	var time := get_anim().get_time()
	var attacking := get_state() == ATTACK
	while attacking and not _cues.is_empty() and time >= _cues[0]:
		_cues.remove_at(0)
		AudioManager.play_sfx_at(CUE_PARRY, get_lock_point())
	var lit := attacking and time >= _light.x and time < _light.z
	if lit and not _lit:
		Fx.warn_flash(self, maxf(_light.y - time, 0.0))  # 消すのは EnemyCombat.finish
	_lit = lit
	if _glow != null:
		_glow.set_lit(lit)


## 登場の合図 listen: 主人公の胸の割れた小鐘が 1 回鳴る。ボスの歌が止まるのは、これを聞いたから（イゼル・沈王）。
func _ring_chest_bell() -> void:
	var player := Game.get_player()
	if player != null:
		AudioManager.play_sfx_at(CHEST_BELL, player.get_lock_point())


# --- 場の中に留める ---

func _keep_inside() -> void:
	if _reach == INF or _progress == Progress.DEAD:
		return
	var out := global_position - _center
	out.y = 0.0
	if out.length() > _reach:
		var edge := _center + out.normalized() * _reach
		global_position = Vector3(edge.x, global_position.y, edge.z)


func _get_body_radius() -> float:
	var capsule := ($Collision as CollisionShape3D).shape as CapsuleShape3D
	return capsule.radius if capsule != null else 0.5
