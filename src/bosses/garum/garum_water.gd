class_name GarumWater
extends Node
## 浅瀬の水しぶきと水の輪。ガルムの子。足・櫂・体が水に触れた所へ出す。
## 効果は使い回し、親は闘技場にする（体と一緒に動かず、体の処理が止まっても最後まで流れる）。
## 水の深さはどこも同じで、床の材質が水でない場（見本の闘技場）では、しぶきだけを小さく出す。

const DEPTH := 0.3  ## 浅瀬の深さ m（world.md 11 章）
const EFFECTS: Dictionary[StringName, String] = {
	&"column": "res://src/bosses/garum/oar_column.tscn",
	&"spray": "res://src/bosses/garum/step_spray.tscn",
	&"ring": "res://src/bosses/garum/water_ring.tscn",
}
const BLADE_BONE := &"WeaponR"
const BLADE_TIP := 3.0  ## 右の握りから、水かきの先の近くまで m
const FEET: Dictionary[String, StringName] = {"L": &"LeftFoot", "R": &"RightFoot"}
const WAKE_STEP := 0.45  ## 水に入った櫂が、これだけ進むたびに輪を残す m
const FAST := 5.0  ## 櫂がこれより速く水を切れば、しぶきも出す m/s
const PLOW_TIME := 0.07  ## 突進の間、体の前に水を割る間隔 秒
const WALL_MASK := 0b11

var _pools: Dictionary[StringName, Array] = {}
var _boss: BossBase
var _surface: float = 0.0
var _wet: bool = false
var _bones: Dictionary[StringName, int] = {}
var _wake_from: Vector3 = Vector3.INF
var _last_tip: Vector3 = Vector3.INF
var _plow: float = 0.0


## center は場の中心の床。
func setup(boss: BossBase, center: Vector3) -> void:
	_boss = boss
	var ground := boss.get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(center + Vector3.UP, center + Vector3.DOWN, WALL_MASK, [boss.get_rid()]))
	_wet = not ground.is_empty() and str((ground["collider"] as Object).get_meta(&"surface", "stone")) == "water"
	_surface = center.y + (DEPTH if _wet else 0.03)
	if not _pools.is_empty():
		return
	for id: StringName in EFFECTS:
		var scene := load(EFFECTS[id]) as PackedScene
		var pool: Array[FxEffect] = []
		pool.append(scene.instantiate() as FxEffect)
		while pool.size() < pool[0].pool_size:
			pool.append(scene.instantiate() as FxEffect)
		for effect: FxEffect in pool:
			effect.process_mode = Node.PROCESS_MODE_PAUSABLE
			effect.top_level = true
			boss.get_parent().add_child(effect)
		_pools[id] = pool
	for bone: StringName in [BLADE_BONE] + FEET.values():
		_bones[bone] = boss.get_anim().get_skeleton().find_bone(bone)


## 水面の高さ。水が無い場では床。
func get_surface() -> float:
	return _surface


## 刻みごと。水に入った櫂の跡と、突進が割る水。
func follow(delta: float, plowing: bool) -> void:
	if not _wet or _boss == null:
		return
	var tip := _get_tip()
	if tip.y < _surface:
		if _wake_from == Vector3.INF or _flat(tip - _wake_from) > WAKE_STEP:
			var speed := _flat(tip - _last_tip) / delta if _last_tip != Vector3.INF else 0.0
			_wake_from = tip
			_play(&"ring", tip, 0.7)
			if speed > FAST:
				_play(&"spray", tip, 1.2)
	else:
		_wake_from = Vector3.INF
	_last_tip = tip
	_plow = maxf(_plow - delta, 0.0)
	if plowing and _plow <= 0.0:
		_plow = PLOW_TIME
		var side := _boss.get_facing().cross(Vector3.UP) * randf_range(-0.7, 0.7)
		_play(&"spray", _boss.global_position + _boss.get_facing() * 0.6 + side, 1.7)
		_play(&"ring", _boss.global_position, 1.6)


## 水かきが水を打つ（full）か、沈める。far なら、輪が場の端まで広がる（登場）。
func strike(full: bool, far: bool) -> void:
	var tip := _get_tip()
	if not full:
		_play(&"spray", tip, 0.9)
		_play(&"ring", tip, 1.2)
		return
	_play(&"column", tip, 1.0)
	_play(&"ring", tip, 17.0 if far else 3.2, 3.6 if far else 1.2)
	_play(&"ring", tip, 9.0 if far else 1.8, 3.0 if far else 0.9)


func step(foot: String) -> void:
	var at := _get_bone_point(FEET.get(foot, &"RightFoot"), 0.0)
	_play(&"ring", at, 0.8)
	_play(&"spray", at, 0.6)


## 石突きを突く。
func brace() -> void:
	var at := _get_bone_point(BLADE_BONE, -1.3)
	_play(&"spray", at, 1.0)
	_play(&"ring", at, 1.8)


## 座り込む。
func sit() -> void:
	_play(&"column", _boss.global_position, 0.7)
	_play(&"ring", _boss.global_position, 3.6, 1.8)


## 体が水に崩れる間、足もとから輪としずくを出し続ける。
func dissolve(at: Vector3, seconds: float) -> void:
	_play(&"ring", at, 4.5, 2.6)
	var beats := 9
	for beat: int in beats:
		await get_tree().create_timer(seconds / beats, false, true).timeout
		if not is_inside_tree():
			return
		var way := Vector3.FORWARD.rotated(Vector3.UP, randf() * TAU) * randf_range(0.1, 0.6)
		_play(&"spray", at + way, lerpf(1.5, 0.8, float(beat) / beats))
		if beat % 2 == 0:
			_play(&"ring", at + way, 1.8)


func _exit_tree() -> void:
	for id: StringName in _pools:
		for effect: Variant in _pools[id]:
			if is_instance_valid(effect):
				(effect as FxEffect).queue_free()
	_pools.clear()


# --- 中身 ---

func _get_tip() -> Vector3:
	return _get_bone_point(BLADE_BONE, BLADE_TIP)


func _get_bone_point(bone: StringName, along: float) -> Vector3:
	var skeleton := _boss.get_anim().get_skeleton()
	return skeleton.global_transform * skeleton.get_bone_global_pose(_bones[bone]) * Vector3(0.0, along, 0.0)


func _flat(way: Vector3) -> float:
	return Vector2(way.x, way.z).length()


## 水面に出す。seconds を渡すと、消えるまでの長さを変える。
func _play(id: StringName, at: Vector3, size: float, seconds: float = 0.0) -> void:
	if _pools.is_empty() or id == &"ring" and not _wet:
		return
	var pick: FxEffect = null
	for effect: FxEffect in _pools[id]:
		if not effect.is_playing():
			pick = effect
			break
		if pick == null or effect.get_age() / effect.seconds > pick.get_age() / pick.seconds:
			pick = effect
	if id == &"ring":
		pick.seconds = seconds if seconds > 0.0 else 0.9
	pick.play(Vector3(at.x, _surface + 0.015, at.z), Vector3.UP, size)
