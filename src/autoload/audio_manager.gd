extends Node
## 曲・効果音・環境音の再生（architecture.md 5.7）。
# STUB: AUD-1 … 今は何も鳴らさない。無い音は debug ビルドで 1 回だけ警告する。

@warning_ignore_start("unused_parameter")

var _warned: Dictionary[String, bool] = {}


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


## 位置の無い効果音。
func play_sfx(id: StringName, volume_db: float = 0.0) -> void:
	_warn_missing("効果音", id)


func play_sfx_at(id: StringName, position: Vector3, volume_db: float = 0.0) -> void:
	_warn_missing("効果音", id)


func play_ui(id: StringName) -> void:
	_warn_missing("画面の音", id)


## 同じ曲なら何もしない。
func play_music(id: StringName, fade: float = 1.5) -> void:
	_warn_missing("曲", id)


func stop_music(fade: float = 1.5) -> void:
	pass


## 沈王の 2 段階目。
func set_music_layer(layer: int, fade: float = 1.0) -> void:
	pass


func set_ambience(id: StringName, fade: float = 2.0) -> void:
	_warn_missing("環境音", id)


## 鐘の音を立てる。
func duck_music(db: float, seconds: float) -> void:
	pass


## 終了前に必ず呼ぶ。
func stop_all() -> void:
	pass


## 空の ID は「無し」の指定なので警告しない。
func _warn_missing(kind: String, id: StringName) -> void:
	var key := "%s %s" % [kind, id]
	if OS.is_debug_build() and id != &"" and not _warned.has(key):
		_warned[key] = true
		push_warning("AudioManager: 無い音: " + key)
