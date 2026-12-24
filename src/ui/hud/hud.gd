class_name Hud
extends Control
## 戦闘中の表示の根（docs/design/ui.md 5 章）。部品を並べ、値を渡し、濃さを決める。UiRoot の子 Hud に付ける。
## 値は Player・GameState・Events から受け取るだけで、ここには持たない。

const VEIL := preload("res://assets/fx/hurt_veil.gdshader")
const VEIL_LEVEL := 0.45  ## 体力が少ない間の、画面の縁の暗さ
const FIGHT_HOLD := 5.0  ## 最後に当てた・受けてから、戦いとみなす秒
const QUIET_WAIT := 3.0  ## 全部満ちてから消えるまでの秒
const HINT_SECONDS := 300.0  ## 遊び始めからこの間は、戦いのたびにボタンの絵を出す
const CLEAR := &"art_clear"
const ECHO_SCREENS: Array[StringName] = [&"rest"]  ## 残響をここから見せる画面。shop・forge・level_up は、自分の中に出す

var _player: Player
var _fight: float = 0.0
var _boss: bool = false
var _was_fighting: bool = false  ## 前のフレームで戦っていた。外からは is_fighting で読む
var _quiet: float = 0.0
var _bars := HudBars.new()
var _bell := HudBell.new()
var _slots := HudSlots.new()
var _echoes := HudEchoes.new()
var _lock := HudLock.new()
var _foes := HudFoes.new()
var _prompt := HudPrompt.new()
var _boss_bar := BossBar.new()
var _veil := ColorRect.new()
var _veil_material := ShaderMaterial.new()
var _veil_level: float = 0.0


func _ready() -> void:
	_veil_material.shader = VEIL
	_veil.material = _veil_material
	_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	for part: Control in [_veil, _foes, _lock, _bars, _bell, _slots, _echoes, _prompt, _boss_bar]:
		add_child(part)
	UiStyle.place(_bars, HudBars.RECT, Vector2(0.5, 1.0))
	UiStyle.place(_bell, HudBell.RECT, Vector2(0.5, 1.0))
	UiStyle.place(_slots, HudSlots.RECT, Vector2(0.0, 1.0))
	UiStyle.place(_echoes, HudEchoes.RECT, Vector2(1.0, 0.0))
	UiStyle.place(_prompt, HudPrompt.RECT, Vector2(1.0, 1.0))
	UiStyle.place(_boss_bar, BossBar.RECT, Vector2(0.5, 0.0))
	Events.player_spawned.connect(_on_player_spawned)
	Events.hit_landed.connect(_on_hit_landed)
	Events.critical_landed.connect(_on_critical_landed)
	Events.boss_started.connect(_on_boss_started)
	Events.boss_phase_changed.connect(func(_who: BossBase, _phase: int) -> void: _boss_bar.change_phase())
	Events.boss_ended.connect(_on_boss_ended)
	Events.echoes_changed.connect(_on_echoes_changed)
	Events.heal_charges_changed.connect(func(now: int, most: int) -> void: _slots.set_charges(now, most))
	Events.weapon_changed.connect(func(id: StringName) -> void: _slots.set_weapon(id, GameState.get_weapon_level(id)))
	GameState.stats_changed.connect(
			func() -> void: _slots.set_weapon_level(GameState.get_weapon_level(GameState.get_current_weapon())))
	Events.art_changed.connect(_set_art)
	InputDevice.kind_changed.connect(func(_kind: InputDevice.Kind) -> void: _slots.show_hints())


func _process(delta: float) -> void:
	visible = is_instance_valid(_player)  # 題の画面などでは、丸ごと出さない
	if not visible:
		return
	_fight = maxf(_fight - delta, 0.0)
	var locked := _get_locked()
	var fighting := _fight > 0.0 or _boss or locked != null or _is_noticed()
	var gone := Game.get_mode() != Game.Mode.PLAYING or not _player.is_alive()
	if fighting and not _was_fighting and GameState.get_play_seconds() < HINT_SECONDS:
		_slots.show_hints()
	_was_fighting = fighting
	var full := _bars.is_resting() and _bell.is_full()
	_quiet = _quiet + delta if full else 0.0
	# 上から順に: 戦い・傷・歩き・静か
	var level := 1.0
	var card_level := 1.0
	if not fighting and not _bars.is_hurt():
		level = 0.45 if _quiet < QUIET_WAIT else 0.0
		card_level = 0.35 if _quiet < QUIET_WAIT else 0.0
	_bell.cracked = _bars.is_low()
	_show_clear()
	_slots.art_ready = _bell.is_art_ready()
	for part: HudPart in [_bars, _bell, _slots, _echoes]:
		part.call(&"advance", delta)
	_bars.fade(level, gone, delta)
	_bell.fade(level, gone, delta)
	_slots.fade(card_level, gone, delta)
	var ui := Game.get_ui()
	var counting := ui != null and ui.get_top() in ECHO_SCREENS
	_echoes.fade(1.0 if counting else 0.6 if fighting else 0.0, gone and not counting and not _echoes.is_sinking(), delta)
	_lock.advance(gone, delta)
	_prompt.advance(_player.get_nearest_interactable(), gone or ui != null and ui.is_reading(), delta)
	_boss_bar.advance(delta)
	_boss_bar.fade(1.0 if _boss_bar.is_wanted() else 0.0, gone, delta)
	_foes.visible = not gone
	_foes.advance(locked, delta)
	_veil_level = move_toward(_veil_level, VEIL_LEVEL if _bars.is_low() and not gone else 0.0, delta)
	_veil.visible = _veil_level > 0.0
	_veil_material.set_shader_parameter(&"level", _veil_level)


## 戦いの最中か（docs/design/ui.md 5.3）。敵が気づいている・ロックオン中・ボス戦・当てた後と受けた後の 5 秒。
func is_fighting() -> bool:
	return is_instance_valid(_player) and _was_fighting


func _get_locked() -> ActorBase:
	var camera := Game.get_camera()
	return camera.get_lock_on().get_target() if camera != null else null


## 気づいている敵がいるか。
func _is_noticed() -> bool:
	for node: Node in get_tree().get_nodes_in_group(&"enemy"):
		var enemy := node as EnemyBase
		if enemy != null and enemy.is_alive() and enemy.is_aggro():
			return true
	return false


## 開始と復帰。どの値も、動きを付けずに合わせる。
func _on_player_spawned(player: Player) -> void:
	if player != _player:
		_player = player
		(player.get_node(^"Health") as Health).changed.connect(
				func(now: float, most: float) -> void: _bars.set_health(now, most))
		(player.get_node(^"Stamina") as Stamina).changed.connect(_bars.set_stamina)
		player.resonance_changed.connect(func(now: float, most: float) -> void: _bell.set_resonance(now, most))
		player.action_denied.connect(_on_action_denied)
	var health := player.get_node(^"Health") as Health
	var stamina := player.get_node(^"Stamina") as Stamina
	_bars.set_health(health.get_current(), health.get_maximum(), true)
	_bars.set_stamina(stamina.get_current(), stamina.get_maximum())
	_bell.set_resonance(player.get_resonance(), DataDB.get_growth().resonance_max, true)
	_slots.set_charges(GameState.get_heal_charges(), GameState.get_heal_max(), true)
	var weapon := GameState.get_current_weapon()
	_slots.set_weapon(weapon, GameState.get_weapon_level(weapon), true)
	_set_art(GameState.get_current_art(), true)
	_echoes.set_total(GameState.get_echoes())
	_fight = 0.0
	_boss = false  # ボス戦の途中でタイトルへ戻った後
	_boss_bar.clear()
	for part: HudPart in [_bars, _bell, _slots]:
		part.bump()


func _on_boss_started(boss: BossBase) -> void:
	_boss = true
	_boss_bar.begin(boss)


func _on_boss_ended(_id: StringName, defeated: bool) -> void:
	_boss = false
	_boss_bar.end(defeated)


func _set_art(id: StringName, snap: bool = false) -> void:
	_slots.set_art(id, snap)
	_bell.set_cost(DataDB.get_art(id).cost if id != &"" else 0.0)


## 清鐘の残り。
func _show_clear() -> void:
	var art := DataDB.get_art(CLEAR)
	var left := _player.get_clear_left()
	_bell.set_clear(left, art.duration, left <= art.warn_time)


func _on_action_denied(reason: StringName) -> void:
	if reason == &"stamina":
		_bars.deny()
		AudioManager.play_ui(&"ui_no_stamina")
	elif reason == &"heal":
		_slots.deny_heal()
	elif reason == &"art":
		_slots.deny_art()
	elif reason == &"weapon":
		_slots.deny_weapon()
	else:
		_bell.deny()


func _on_hit_landed(hit: HitData, result: HitResult) -> void:
	if result.outcome == Defs.Outcome.NONE or not is_instance_valid(result.target):
		return
	var mine := is_instance_valid(hit.attacker) and hit.attacker is Player
	if mine or result.target is Player:
		_fight = FIGHT_HOLD
	if mine and result.damage_dealt > 0.0 and not result.target is BossBase:
		_foes.note_hit(result.target, result.damage_dealt)


func _on_critical_landed(attacker: ActorBase, target: ActorBase, _kind: Defs.CriticalKind) -> void:
	if attacker is Player:
		_fight = FIGHT_HOLD
		if not target is BossBase:
			_foes.note_hit(target, 0.0)


func _on_echoes_changed(total: int, delta: int) -> void:
	_echoes.change(total, delta, delta < 0 and is_instance_valid(_player) and not _player.is_alive())
