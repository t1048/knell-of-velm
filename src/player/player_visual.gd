class_name PlayerVisual
extends Node
## 主人公の見た目: クリップの選び方と、武器・盾の付け替え。Player の子。再生そのものは AnimDriver。

const WEAPON_PATH := "res://assets/characters/weapons/%s.glb"
const SHIELD := &"keeper_shield"

## .glb にまだ無いクリップの代わり。無ければ右へたどる。入れば、ここを直さなくてもそのクリップが出る。
const SUBSTITUTES: Dictionary[StringName, StringName] = {
	&"walk_f": &"run_f",
	&"run_b": &"run_f",
	&"run_l": &"run_f",
	&"run_r": &"run_f",
	&"sprint": &"run_f",
	&"fall": &"idle",
	&"land": &"idle",
	&"dodge_b": &"dodge_f",
	&"dodge_l": &"dodge_f",
	&"dodge_r": &"dodge_f",
	&"backstep": &"dodge_f",
}
const RATE_MIN := 0.35  ## 走り出しで足が止まって見えないようにする、再生の速さの下限
const RATE_MAX := 1.3

var _anim: AnimDriver
var _clips: Dictionary = {}
var _weapon: StringName


func setup(anim: AnimDriver, character: StringName) -> void:
	_anim = anim
	_clips = DataDB.get_clips(character)
	_anim.setup(character)
	_anim.attach_weapon(&"WeaponL", load(WEAPON_PATH % SHIELD) as PackedScene)
	if OS.is_debug_build():
		_print_substitutes()


func show_weapon(id: StringName) -> void:
	if id == _weapon:
		return
	_weapon = id
	var path := WEAPON_PATH % id
	_anim.attach_weapon(&"WeaponR", load(path) as PackedScene if ResourceLoader.exists(path) else null)


## 実際に見せるクリップ。
func resolve(clip: StringName) -> StringName:
	while not _anim.has_clip(clip) and SUBSTITUTES.has(clip):
		clip = SUBSTITUTES[clip]
	return clip


## 移動の動き。speed は体の速さ m/s で、足の運びをそれに合わせる。
func loop_stride(clip: StringName, speed: float) -> void:
	clip = resolve(clip)
	var natural: float = _clips.get(clip, {}).get("speed", 0.0)
	_anim.play_loop(clip, clampf(speed / natural, RATE_MIN, RATE_MAX) if natural > 0.0 else 1.0)


func loop(clip: StringName, blend: float = 0.15) -> void:
	_anim.play_loop(resolve(clip), 1.0, blend)


func play_once(clip: StringName, blend: float = 0.08) -> void:
	_anim.play_clip(resolve(clip), blend)


## data の長さ。代わりのクリップを見せていても、状態の長さは元のクリップのもの。
func get_length(clip: StringName) -> float:
	return _clips.get(clip, {}).get("length", 0.0)


func is_loop(clip: StringName) -> bool:
	return _clips.get(clip, {}).get("loop", false)


func _print_substitutes() -> void:
	var lines: Array[String] = []
	for clip: StringName in SUBSTITUTES:
		if resolve(clip) != clip:
			lines.append("%s → %s" % [clip, resolve(clip)])
	if not lines.is_empty():
		print("PlayerVisual: まだ無いクリップの代わり: ", ", ".join(lines))
