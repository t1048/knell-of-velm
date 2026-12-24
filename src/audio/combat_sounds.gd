class_name CombatSounds
extends Node
## 戦いの出来事 → 効果音の ID（audio.md 3.1）。体の動きの表に書いた音と足音も、ここでつなぐ。
## 1 回の命中で鳴る音は、_on_hit_landed の 1 か所だけで決める。

const PARRY_CHAIN: Array[StringName] = [&"parry", &"parry_2", &"parry_3"]
const SALT := &"salt_burst"
const POLL := 0.25  ## 敵が気づいているかを調べる間隔 秒
const GUARD_REST := 0.25  ## 盾を下ろしてからこの秒を過ぎて構えたら、構えの音を鳴らす
const CHEST := 0.85  ## 音の高さ。lock_height に対する割合

var _player: Player
var _clock: float = 0.0  ## ポーズの間は進まない
var _poll: float = 0.0
var _aggro: bool = false
var _guard_rest: float = INF
var _chain: int = 0  ## 続けて受け流した回数
var _chain_from: int = 0  ## その相手の instance_id
var _chain_time: float = -INF
var _chime: bool = false  ## 清鐘の間


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE
	get_tree().node_added.connect(_on_node_added)
	Events.player_spawned.connect(_on_player_spawned)
	Events.hit_landed.connect(_on_hit_landed)
	Events.critical_landed.connect(_on_critical_landed)
	Events.enemy_died.connect(_on_enemy_died)
	Events.boss_ended.connect(_on_boss_ended)
	Events.weapon_changed.connect(_on_weapon_changed)
	Events.item_gained.connect(_on_item_gained)
	Events.heal_charges_changed.connect(_on_heal_charges_changed)
	Events.echo_pool_changed.connect(_on_echo_pool_changed)


func _physics_process(delta: float) -> void:
	_clock += delta
	_update_guard(delta)
	_poll -= delta
	if _poll <= 0.0:
		_poll = POLL
		_aggro = get_tree().get_nodes_in_group(&"enemy").any(func(node: Node) -> bool:
			return node is EnemyBase and (node as EnemyBase).is_alive() and (node as EnemyBase).is_aggro())


## 気づいている敵がいるか。
func is_aggro() -> bool:
	return _aggro


## 清鐘の効果の間、命中に澄んだ音を重ねる。
func set_chime(active: bool) -> void:
	_chime = active


# --- 体 ---

## どの体も、置かれたときに自動でつながる。敵の声・振り・合図は EnemyBase が鳴らすので、敵は足音だけ。
func _on_node_added(node: Node) -> void:
	var anim := node as AnimDriver
	if anim != null and anim.get_parent() is ActorBase:
		var actor := anim.get_parent() as ActorBase
		if not anim.action_event.is_connected(_on_action_event):
			anim.action_event.connect(_on_action_event.bind(actor))


func _on_action_event(event_name: StringName, value: String, actor: ActorBase) -> void:
	if event_name == &"sfx" and not actor is EnemyBase:
		_play_on(actor, StringName(value))
	elif event_name == &"foot":
		var steps := actor.get_node_or_null(^"FootstepPlayer") as FootstepPlayer
		if steps == null:
			steps = FootstepPlayer.new()
			steps.name = "FootstepPlayer"
			steps.setup(actor)
			actor.add_child(steps)
		steps.step(StringName(value))


func _on_player_spawned(player: Player) -> void:
	_chain = 0
	if player == _player:
		return
	_player = player
	player.state_changed.connect(_on_player_state)
	player.charge_ready.connect(func() -> void: _play_on(player, &"charge_ready"))


func _on_player_state(state: StringName) -> void:
	match state:
		Player.PARRY:
			_play_on(_player, &"parry_swing")
		Player.DODGE:
			_play_on(_player, &"dodge_roll" if _player.get_wish() != Vector3.ZERO else &"dodge_step")
		Player.LAND:
			_play_on(_player, &"land")
		Player.USE_ITEM:
			_play_on(_player, &"drink" if GameState.get_heal_charges() > 0 else &"drink_empty")


func _update_guard(delta: float) -> void:
	if not is_instance_valid(_player) or _player.get_current_state() == null:
		return
	if _player.get_current_state().shows_guard():
		if _guard_rest > GUARD_REST and _player.get_state() == Player.MOVE:
			_play_on(_player, &"guard_up")
		_guard_rest = 0.0
	elif _player.get_state() == Player.MOVE:
		_guard_rest += delta


# --- 命中 ---

func _on_hit_landed(hit: HitData, result: HitResult) -> void:
	var target := result.target
	if not is_instance_valid(target):
		return
	var mix := AudioManager.get_mix()
	var at := hit.position
	match result.outcome:
		Defs.Outcome.BLOCKED:
			AudioManager.play_sfx_at(&"block", at)
		Defs.Outcome.GUARD_BROKEN:
			AudioManager.play_sfx_at(&"guard_break", at)
		Defs.Outcome.EVADED:
			_play_on(target, &"evade")
		Defs.Outcome.PARRIED:
			AudioManager.play_sfx_at(_next_parry(hit.attacker), at)
		Defs.Outcome.HIT, Defs.Outcome.KILLED when target is Player:
			var heavy := result.poise_broken or result.outcome == Defs.Outcome.KILLED
			_play_on(target, &"hurt_heavy" if heavy else &"hurt_light")
			AudioManager.play_sfx_at(&"hit_light", at, mix.under_hurt_db)
		Defs.Outcome.HIT, Defs.Outcome.KILLED:
			var broke := result.just_broken and result.outcome == Defs.Outcome.HIT
			AudioManager.play_sfx_at(_contact(hit, target), at, mix.under_break_db if broke or hit.glancing else 0.0)
			if _chime and hit.attacker is Player:
				AudioManager.play_sfx_at(&"hit_clear", at)
			if broke:
				_play_on(target, &"poise_break")
			if result.outcome == Defs.Outcome.KILLED and not target is EnemyBase:
				_play_down(target)  # EnemyBase は enemy_died で鳴らす


func _contact(hit: HitData, target: ActorBase) -> StringName:
	var salt := target is EnemyBase and (target as EnemyBase).get_enemy_data().hit_fx == SALT
	if hit.weight == Defs.HitWeight.LIGHT:
		return &"hit_salt" if salt else &"hit_light"
	return &"hit_salt_heavy" if salt else &"hit_heavy"


## 同じ相手に続けて受け流すと D → F → E♭ と進み、D へ戻る。大鐘の 4 音目は鳴らさない（audio.md 1.2）。
func _next_parry(attacker: ActorBase) -> StringName:
	var from := attacker.get_instance_id() if is_instance_valid(attacker) else 0
	if from != _chain_from or _clock - _chain_time > AudioManager.get_mix().parry_chain_time:
		_chain = 0
	var id := PARRY_CHAIN[_chain % PARRY_CHAIN.size()]
	_chain += 1
	_chain_from = from
	_chain_time = _clock
	return id


func _on_critical_landed(_attacker: ActorBase, target: ActorBase, _kind: Defs.CriticalKind) -> void:
	_play_on(target, &"crit_stab")
	var at := target.get_lock_point()
	AudioManager.play_later(&"crit_pull", at, AudioManager.get_mix().pull_delay)


func _on_enemy_died(enemy: EnemyBase, _echoes: int) -> void:
	if not enemy is BossBase:
		_play_down(enemy)


func _play_down(target: ActorBase) -> void:
	_play_on(target, &"enemy_down")
	AudioManager.play_later(&"echo_gain", target.get_lock_point(), AudioManager.get_mix().echo_delay)


func _on_boss_ended(_boss_id: StringName, defeated: bool) -> void:
	if defeated:
		AudioManager.play_sfx(&"boss_down")


# --- そのほか ---

func _on_weapon_changed(_weapon_id: StringName) -> void:
	if Game.get_mode() == Game.Mode.PLAYING and is_instance_valid(_player):
		_play_on(_player, &"weapon_swap")


## 休息で満ちたときや器を拾ったときは鳴らさない。
func _on_heal_charges_changed(_current: int, _maximum: int) -> void:
	if is_instance_valid(_player) and _player.get_state() == Player.USE_ITEM:
		_play_on(_player, &"heal")


## 買い物でもらった物は、画面の音が鳴る。
func _on_item_gained(_item_id: StringName, _count: int) -> void:
	if Game.get_mode() == Game.Mode.PLAYING and is_instance_valid(_player):
		_play_on(_player, &"pickup")


## 保存を読んだときにも出るので、落とすのは死亡、拾うのは操作中だけ。
func _on_echo_pool_changed(exists: bool) -> void:
	if not is_instance_valid(_player):
		return
	if exists and not _player.is_alive():
		_play_on(_player, &"echo_drop")
	elif not exists and Game.get_mode() == Game.Mode.PLAYING and _player.is_alive():
		_play_on(_player, &"echo_recover")


## 体の胸の高さで鳴らす。
func _play_on(actor: ActorBase, id: StringName) -> void:
	AudioManager.play_sfx_at(id, actor.global_position + Vector3.UP * actor.lock_height * CHEST)
