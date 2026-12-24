extends Node
## 曲・効果音・環境音の再生の窓口（architecture.md 5.7、audio.md）。中身は src/audio/ の部品。
## 出来事に合わせて鳴らすのは CombatSounds（効果音）と SceneSounds（曲・環境音）。
## 無い音は、debug ビルドで 1 回だけ警告して無音で続ける。

const PLACE_FADE := 2.0
const EXIT_WAIT_MSEC := 200

var _library := SoundLibrary.new()
var _mixer := AudioMixer.new()
var _sfx := SfxPlayer.new()
var _loops := LoopBank.new()
var _music := MusicPlayer.new()
var _ambience := AmbiencePlayer.new()
var _combat := CombatSounds.new()
var _scene := SceneSounds.new()
var _zones: Array[AmbienceZone] = []  ## 今入っている物。最後が効く
var _run: int = 0  ## 増えると、待っている音（play_later）を捨てる
var _warned: Dictionary[String, bool] = {}


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func _ready() -> void:
	for part: Node in [_mixer, _sfx, _loops, _music, _ambience, _combat, _scene]:
		part.name = (part.get_script() as Script).get_global_name()
		add_child(part)
	_mixer.setup(_library.mix)
	_sfx.setup(_library, _mixer)
	_loops.setup(_library)
	_music.setup(_library)
	_ambience.setup(_library, _sfx)
	_scene.setup(_mixer)


func _process(delta: float) -> void:
	_library.load_some()
	if not get_tree().paused:
		_music.update_fight(_combat.is_aggro(), delta)
	_ambience.set_quiet(_combat.is_aggro() or _scene.is_boss_fight())


## 止めた音は、音のスレッドが次の区切りまで持っている。その前に終わると、リークのエラーが出る。
func _exit_tree() -> void:
	stop_all()
	OS.delay_msec(EXIT_WAIT_MSEC)


# --- 効果音 ---

## 位置の無い効果音。
func play_sfx(id: StringName, volume_db: float = 0.0) -> void:
	if not _sfx.play_flat(id, volume_db):
		_warn_missing("効果音", id)


func play_sfx_at(id: StringName, position: Vector3, volume_db: float = 0.0) -> void:
	if not _sfx.play_at(id, position, volume_db):
		_warn_missing("効果音", id)


## 高さも変えて鳴らす（敵の足音）。
func play_step(id: StringName, position: Vector3, volume_db: float, pitch: float) -> void:
	if not _sfx.play_at(id, position, volume_db, pitch):
		_warn_missing("効果音", id)


## seconds 秒後に鳴らす。ポーズの間は待つ。
func play_later(id: StringName, position: Vector3, seconds: float) -> void:
	var run := _run
	await get_tree().create_timer(seconds, false, true).timeout
	if run == _run:
		play_sfx_at(id, position)


func play_ui(id: StringName) -> void:
	if not _sfx.play_flat(id, 0.0, true):
		_warn_missing("画面の音", id)


## owner に付いて鳴り続ける音。owner が消えるか stop_loop で終わる。
func start_loop(id: StringName, owner_node: Node3D) -> void:
	if not _loops.start(id, owner_node):
		_warn_missing("効果音", id)


func stop_loop(id: StringName, owner_node: Node3D) -> void:
	_loops.stop(id, owner_node)


## 鐘技「清鐘」の効果の間 true。主人公の命中に澄んだ音を重ねる。
func set_hit_chime(active: bool) -> void:
	_combat.set_chime(active)


# --- 曲と環境音 ---

## 同じ曲なら何もしない。
func play_music(id: StringName, fade: float = 1.5) -> void:
	_scene.cancel_pending()
	if not _music.play(id, fade):
		_warn_missing("曲", id)


## 曲を先に読んでおく（読む間、少し止まる）。始める瞬間を画に合わせる結末が、暗い間に呼ぶ。
func prepare_music(id: StringName) -> void:
	_music.prepare(id)


func stop_music(fade: float = 1.5) -> void:
	_scene.cancel_pending()
	_music.stop(fade)


## 曲が無い間に呼ぶと、次の曲の始めの層になる。
func set_music_layer(layer: int, fade: float = 1.0) -> void:
	_music.set_layer(layer, fade)


## 今の曲を、土台の層だけにする。
func strip_music(fade: float) -> void:
	var deck := _music.get_current()
	if deck != null:
		for index: int in range(1, deck.data.stems.size()):
			deck.set_stem(index, AudioMixer.SILENT, fade)


## 今の曲の、耳に届いている所。曲の頭からの秒。曲が無いか、まだ出始めていなければ -INF。画面を曲に合わせる結末が使う。
func get_music_time() -> float:
	var deck := _music.get_current()
	return deck.get_heard() if deck != null else -INF


## 今の曲をその場で止める・続ける（結末の間に、窓を離れた・コントローラーが外れた）。
func set_music_paused(paused: bool) -> void:
	var deck := _music.get_current()
	if deck != null:
		deck.set_paused(paused)


## 今の曲の途中へ跳ぶ（結末の確認用）。
func seek_music(seconds: float) -> void:
	var deck := _music.get_current()
	if deck != null:
		deck.seek(seconds)


## ボスごとの始めの層。
func get_boss_layer(music_id: StringName, boss_id: StringName) -> int:
	var data := _library.get_music(music_id)
	return data.by_boss.get(boss_id, 0) if data != null else 0


## 空の ID なら消す。
func set_ambience(id: StringName, fade: float = 2.0) -> void:
	if not _ambience.play(id, fade):
		_warn_missing("環境音", id)


## 鐘の音を立てる。db は下げる量で、正でも負でもよい。環境音も同じだけ下がる。
func duck_music(db: float, seconds: float) -> void:
	_mixer.duck(-absf(db), -absf(db), seconds, 0.4)


# --- AmbienceZone・SceneSounds・足音が使う ---

func enter_zone(zone: AmbienceZone) -> void:
	_zones.erase(zone)
	_zones.append(zone)
	_apply_zone()


func leave_zone(zone: AmbienceZone) -> void:
	if zone in _zones:
		_zones.erase(zone)
		_apply_zone()


func get_mix() -> MixData:
	return _library.mix


## 世界の音だけを止める・続ける。曲・環境音・画面の音は鳴り続ける。
func set_world_paused(paused: bool) -> void:
	_sfx.set_paused(paused)
	_loops.set_paused(paused)


## 世界の音を止める。ambience_fade が 0 以上なら、環境音もその秒で消す。
func stop_world(ambience_fade: float) -> void:
	_run += 1
	_sfx.stop_spatial()
	_loops.stop_all()
	if ambience_fade >= 0.0:
		set_ambience(&"", ambience_fade)


## 終了前に必ず呼ぶ。
func stop_all() -> void:
	_run += 1
	_scene.cancel_pending()
	_sfx.stop_all()
	_loops.stop_all()
	_music.stop_now()
	_ambience.stop_now()
	_library.clear()


## 中にいる領域が無ければ、今の響きのまま。境目のすき間で切り替わらないように。
func _apply_zone() -> void:
	if _zones.is_empty():
		return
	var zone := _zones[-1]
	var room := _library.get_room(zone.room)
	if room == null:
		_warn_missing("部屋の響き", zone.room)
	_mixer.set_room(room)
	_mixer.set_indoor(zone.indoor)
	if zone.changes_place:
		_scene.change_place(zone.ambience, PLACE_FADE, zone.music)


## 空の ID は「無し」の指定なので警告しない。
func _warn_missing(kind: String, id: StringName) -> void:
	var key := "%s %s" % [kind, id]
	if OS.is_debug_build() and id != &"" and not _warned.has(key):
		_warned[key] = true
		push_warning("AudioManager: 無い音: " + key)
