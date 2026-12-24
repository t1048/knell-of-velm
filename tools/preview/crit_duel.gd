extends RefCounted
## character_preview.gd の --mode=duel。致命の一撃を、主人公の実物 (直剣と盾) と 2 体並べて撮る。
##   godot_<ID>_crit_front.png / _crit_back.png        全体の流れ 12 コマ (横から)
##   godot_<ID>_crit_front_close.png / _back_close.png  刺さる・押し込む・抜ける時刻の拡大 (横からと斜め前から)
## 2 体の体の中心の距離は、相手の Hips までの約束 (animation.md 6 章) と同じ。同じ時刻のコマを、両方に同時に当てる。

const Preview = preload("res://tools/preview/character_preview.gd")
const FLOW: Array[float] = [0.0, 0.30, 0.46, 0.50, 0.55, 0.70, 0.90, 1.08, 1.18, 1.25, 1.45, 1.80]
const CLOSE: Array[float] = [0.48, 0.52, 0.55, 0.85, 1.08, 1.16, 1.20, 1.24]

var _p: Preview
var _hero: Node3D


func run(preview: Preview) -> void:
	_p = preview
	_hero = Node3D.new()
	_p.add_child(_hero)
	var visual := Node3D.new()
	visual.rotation_degrees.y = 180.0
	_hero.add_child(visual)
	visual.add_child((load("res://assets/characters/player/player.glb") as PackedScene).instantiate())
	_p.hold(visual, &"WeaponR", "res://assets/characters/weapons/%s.glb" % _p.arm)
	_p.hold(visual, &"WeaponL", "res://assets/characters/weapons/keeper_shield.glb")
	var clips: Dictionary = _p.info["clips"]
	if clips.has("crit_victim_front"):
		# 相手は原点で -Z を向く。主人公はその正面に、向かい合って立つ
		_hero.position = Vector3(0, 0, -_p.distances[0])
		_hero.rotation_degrees.y = 180.0
		await _shoot("front", -_p.distances[0] * 0.5, [90.0, 55.0], 1.05)
	if clips.has("crit_victim_back"):
		# 主人公は背後に、同じ向きで立つ
		_hero.position = Vector3(0, 0, _p.distances[1])
		_hero.rotation_degrees.y = 0.0
		await _shoot("back", _p.distances[1] * 0.4, [90.0, 40.0], 1.15)
	_hero.free()


func _shoot(side: String, middle: float, turns: Array[float], height: float) -> void:
	var player: AnimationPlayer = _hero.find_child("AnimationPlayer", true, false)
	var shots: Array[Image] = []
	for time: float in FLOW:
		_both(player, side, time)
		_p.look(90.0, 0.35, 5.0, Vector3(0, 0.95, middle))
		shots.append(await _p.shot(Vector2i(420, 360)))
	_p.save(shots, 6, "godot_%s_crit_%s%s.png" % [_p.character, side, _tail()])
	shots.clear()
	for azimuth: float in turns:
		for time: float in CLOSE:
			_both(player, side, time)
			_p.look(azimuth, 0.15, 2.5, Vector3(0, height, middle * 0.4))
			shots.append(await _p.shot(Vector2i(460, 440)))
	_p.save(shots, 4, "godot_%s_crit_%s_close%s.png" % [_p.character, side, _tail()])


## 直剣でないときは、画像の名前の終わりに武器の名前を付ける
func _tail() -> String:
	return "" if _p.arm == "keeper_sword" else "_" + _p.arm


func _both(player: AnimationPlayer, side: String, time: float) -> void:
	_p.pose("crit_victim_" + side, time)
	player.play("crit_" + side)
	player.seek(minf(time, player.current_animation_length), true)
	player.pause()
