class_name SceneSounds
extends Node
## 場面 → 曲・環境音・下げる規則（audio.md 2.5・5.3）。区域・ボス・死亡・休息・結末の出来事を聞く。

const TITLE := &"title"
const REGION_WAIT := 4.0  ## 新しい区域に出てから曲まで。環境音だけの間
const REGION_FADE := 6.0
const RESPAWN_WAIT := 3.0
const VICTORY_WAIT := 15.0
const BOSS_FADE := 0.05
const SCREEN_HOLDS: Dictionary[StringName, StringName] = {  ## 画面 → 下げる規則
	&"rest": &"rest", &"travel": &"rest", &"level_up": &"rest", &"dialogue": &"talk", &"message": &"talk",
}

var _mixer: AudioMixer
var _region_music: StringName  ## 今の区域の曲
var _pending: StringName  ## 待ってから入れる曲
var _pending_left: float = 0.0
var _pending_fade: float = 0.0
var _phase_left: float = INF
var _mode := Game.Mode.TITLE  ## 前の流れ
var _boss: bool = false
var _screen_hold: StringName


func setup(mixer: AudioMixer) -> void:
	_mixer = mixer
	Game.mode_changed.connect(_on_mode_changed)
	get_tree().node_added.connect(_on_node_added)
	Events.region_entered.connect(_on_region_entered)
	Events.boss_started.connect(_on_boss_started)
	Events.boss_phase_changed.connect(_on_boss_phase_changed)
	Events.boss_ended.connect(_on_boss_ended)
	Events.player_died.connect(_on_player_died)
	Events.player_spawned.connect(_on_player_spawned)
	Events.ending_started.connect(_on_ending_started)


func _process(delta: float) -> void:
	if get_tree().paused:
		return
	_phase_left -= delta
	if _phase_left <= 0.0:
		_phase_left = INF
		AudioManager.set_music_layer(1, BOSS_FADE)
	if _pending != &"":
		_pending_left -= delta
		if _pending_left <= 0.0:
			AudioManager.play_music(_pending, _pending_fade)


func is_boss_fight() -> bool:
	return _boss


## 待っている曲をやめる。ほかの曲が始まる・止まるときに AudioManager が呼ぶ。
func cancel_pending() -> void:
	_pending = &""


## 区域や通路に入った。曲を替えるときは消して、環境音だけの間を置いてから入れる。music が空なら曲なし。
func change_place(ambience: StringName, ambience_fade: float, music: StringName) -> void:
	AudioManager.set_ambience(ambience, ambience_fade)
	if music == _region_music:
		return
	_region_music = music
	if _boss:
		return
	AudioManager.stop_music(3.0)
	_queue_music(music, REGION_WAIT, REGION_FADE)


func _queue_music(id: StringName, wait: float, fade: float) -> void:
	_pending = id
	_pending_left = wait
	_pending_fade = fade


func _on_mode_changed(mode: Game.Mode) -> void:
	_mixer.set_paused(mode == Game.Mode.PAUSED)
	AudioManager.set_world_paused(mode == Game.Mode.PAUSED)
	var before := _mode
	_mode = mode
	match mode:
		Game.Mode.PLAYING:
			if before == Game.Mode.SCRIPTED and _phase_left < INF:  # 変わり目の演出を飛ばした。大鐘の時刻を待たずに、次の層を入れる
				_phase_left = 0.0
		Game.Mode.TITLE:
			_forget()
			AudioManager.stop_world(0.5)
			AudioManager.play_music(TITLE, 0.5)
		Game.Mode.LOADING:
			AudioManager.stop_world(-1.0)
			AudioManager.stop_music(1.5)
			_region_music = &""


## 表に無い区域（検証用の部屋）では、曲も環境音も鳴らさない。
func _on_region_entered(region_id: StringName) -> void:
	if not DataDB.get_ids(&"region").has(region_id):
		change_place(&"", 2.5, &"")
		return
	var region := DataDB.get_region(region_id)
	change_place(region.ambience, 2.5, region.music)


func _on_boss_started(boss: BossBase) -> void:
	_boss = true
	_mixer.hold(&"boss")
	var data := boss.get_boss_data()
	if data == null:
		return
	AudioManager.stop_music(0.0)
	AudioManager.set_music_layer(AudioManager.get_boss_layer(data.music, boss.actor_id), 0.0)
	AudioManager.play_music(data.music, BOSS_FADE)


## 低い弦（0 番）だけを残し、変わり目の動きが終わる頃（沈王は大鐘の時刻）に次の層を入れる。
func _on_boss_phase_changed(boss: BossBase, _phase: int) -> void:
	if boss.get_boss_data() != null:
		AudioManager.strip_music(0.5)
		var mix := AudioManager.get_mix()
		_phase_left = mix.phase_waits.get(boss.actor_id, mix.phase_wait)


func _on_boss_ended(_boss_id: StringName, defeated: bool) -> void:
	_end_boss()
	AudioManager.stop_music(0.2 if defeated else 0.3)
	if defeated:
		_queue_music(_region_music, VICTORY_WAIT, REGION_FADE)


func _on_player_died(_position: Vector3) -> void:
	_end_boss()
	AudioManager.stop_music(0.3)
	_mixer.hold(&"dead")


func _on_player_spawned(_player: Player) -> void:
	_mixer.unhold(&"dead")
	if _pending == &"" and _region_music != &"":
		_queue_music(_region_music, RESPAWN_WAIT, REGION_FADE)


func _on_ending_started(_ending_id: StringName) -> void:
	_forget()
	AudioManager.stop_music(1.0)
	AudioManager.set_ambience(&"", 1.0)


func _end_boss() -> void:
	_boss = false
	_phase_left = INF
	_mixer.unhold(&"boss")


func _forget() -> void:
	_end_boss()
	_region_music = &""
	_mixer.unhold(&"dead")


# --- 画面 ---

func _on_node_added(node: Node) -> void:
	if node is UiRoot and not (node as UiRoot).screen_changed.is_connected(_on_screen_changed):
		(node as UiRoot).screen_changed.connect(_on_screen_changed)


func _on_screen_changed(top: StringName) -> void:
	var wanted: StringName = SCREEN_HOLDS.get(top, &"")
	if wanted == _screen_hold:
		return
	if _screen_hold != &"":
		_mixer.unhold(_screen_hold)
	_screen_hold = wanted
	if wanted != &"":
		_mixer.hold(wanted)
