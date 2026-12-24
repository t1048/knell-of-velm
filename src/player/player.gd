class_name Player
extends ActorBase
## 主人公（architecture.md 5.1）。シーンは src/player/player.tscn。
# STUB: PLY-1 … 今は動かず、安全な既定値を返す（武器は PLY-2、鐘技のゲージは PLY-6 が埋める）。

@warning_ignore_start("unused_parameter", "unused_signal")

signal state_changed(state: StringName)
signal resonance_changed(current: float, maximum: float)

var _weapon := WeaponData.new()


## 位置・体力・状態を初期化する。
func spawn_at(at: Transform3D) -> void:
	global_transform = at
	reset_physics_interpolation()


## GameState の能力・武器・回復数を読み直す。
func refresh_from_state() -> void:
	pass


func set_control_enabled(enabled: bool) -> void:
	pass


## 終わるまで await できる。
func play_scripted(clip: StringName) -> void:
	pass


func get_weapon() -> WeaponData:
	return _weapon


## 鐘技に使うゲージ 0〜100。
func get_resonance() -> float:
	return 0.0


func add_resonance(amount: float) -> void:
	pass


## 無ければ null。
func get_nearest_interactable() -> Interactable:
	return null


func get_state() -> StringName:
	return &"move"


func get_move_speed() -> float:
	return 0.0
