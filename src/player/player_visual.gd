class_name PlayerVisual
extends Node
## 主人公の見た目: クリップの速さ合わせ、斜め移動のひねり、盾の構えの重ね、武器・盾の付け替え。Player の子。
## 再生そのものは AnimDriver。

const WEAPON_PATH := "res://assets/characters/weapons/%s.glb"
const SHIELD := &"keeper_shield"
const LIGHT_LAYER := 0b10  ## 主人公だけを照らす光 HeroLight が当たる、見た目の層 2（art.md 2 章）
const RATE_MIN := 0.35  ## 走り出しで足が止まって見えないようにする、再生の速さの下限
const RATE_MAX := 1.3
const TWIST_MAX := 45.0  ## 見た目だけを進む向きへひねる角度の上限 度
const TWIST_SPEED := 540.0  ## 度/秒

var _anim: AnimDriver
var _clips: Dictionary = {}
var _weapon: StringName
var _base_yaw: float = 0.0  ## AnimDriver.setup が入れた向き
var _twist: float = 0.0
var _wanted_twist: float = 0.0
var _parts: Array[GeometryInstance3D] = []  ## 体・武器・盾の、今ある全部
var _clear: float = 0.0


func setup(anim: AnimDriver, character: StringName) -> void:
	_anim = anim
	_clips = DataDB.get_clips(character)
	_anim.setup(character)
	_base_yaw = _anim.rotation.y
	_anim.attach_weapon(&"WeaponL", load(WEAPON_PATH % SHIELD) as PackedScene)
	_collect_parts()


## 瞬間移動の後。
func reset() -> void:
	_twist = 0.0
	_wanted_twist = 0.0
	_anim.rotation.y = _base_yaw


## 体が動いた後に、物理の刻みごとに 1 回。
func update(delta: float) -> void:
	_twist = move_toward(_twist, _wanted_twist, TWIST_SPEED * delta)
	_anim.rotation.y = _base_yaw + deg_to_rad(_twist)


## 判定や盾の向き（体の向き）は変えず、見た目だけをひねる。度。左が正。
func set_twist(degrees: float) -> void:
	_wanted_twist = clampf(degrees, -TWIST_MAX, TWIST_MAX)


func show_weapon(id: StringName) -> void:
	if id == _weapon:
		return
	_weapon = id
	var path := WEAPON_PATH % id
	_anim.attach_weapon(&"WeaponR", load(path) as PackedScene if ResourceLoader.exists(path) else null)
	_collect_parts()


## 0 = ふつう、1 = 見えない。カメラが近すぎるときに、毎フレーム呼んでよい。
func set_transparency(clear: float) -> void:
	if clear == _clear:
		return
	_clear = clear
	for part: GeometryInstance3D in _parts:
		part.transparency = clear


## 見た目の部品を集め直す。付け替えるたびに呼ぶ。ふだんの層に加えて HeroLight の層にも載せ、透け具合をそろえる。
func _collect_parts() -> void:
	_parts.assign(_anim.find_children("*", "GeometryInstance3D", true, false))
	for part: GeometryInstance3D in _parts:
		if part is MeshInstance3D:
			part.layers |= LIGHT_LAYER
		part.transparency = _clear


## 移動の動き。speed は体の速さ m/s で、足の運びをそれに合わせる。
func loop_stride(clip: StringName, speed: float) -> void:
	var natural: float = _clips.get(clip, {}).get("speed", 0.0)
	_anim.play_loop(clip, clampf(speed / natural, RATE_MIN, RATE_MAX) if natural > 0.0 else 1.0)


func loop(clip: StringName, blend: float = 0.15) -> void:
	_anim.play_loop(clip, 1.0, blend)


func play_once(clip: StringName, blend: float = 0.08) -> void:
	_anim.play_clip(clip, blend)


## 上半身だけの盾の構え。
func show_guard(up: bool) -> void:
	_anim.set_upper_body(&"guard_idle", 1.0 if up else 0.0)


## data の長さ。
func get_length(clip: StringName) -> float:
	return _clips.get(clip, {}).get("length", 0.0)


func is_loop(clip: StringName) -> bool:
	return _clips.get(clip, {}).get("loop", false)
