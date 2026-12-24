class_name AnimSwayLayer
extends RefCounted
## 布と小鐘の揺れの足し算（architecture.md 12.1 の sway）。
## 揺れの正はクリップに焼いた動き（重さ・風・体との衝突は Blender が計算済み）。ここは、クリップが知らない
## 「コードが体を動かした分」＝向き直りと、走り出し・止まりだけを、列ごとの振り子として足す。同じ動きを二重に数えない。
## 突き抜けと跳ね上がりは、焼いた形より体の側へはほとんど動かさず、水平より上へは足さないことで防ぐ。

const SHARE := 0.5  ## 振り子の角度のうち、足す割合。控えめに見せる
const MAX_TILT := 0.26  ## 足す角度の上限（ラジアン。約 15 度）
const INWARD := 0.15  ## 体の側へ動く分に掛ける
const ROOT_SHARE := 0.5  ## 角度のうち付け根の骨で曲げる割合。残りは先の骨へ均等に
const SPRING := 13.0  ## stiffness 1 の戻りの強さ（1/秒²）
const GRAVITY := 9.8
const MAX_ACCELERATION := 150.0  ## m/s²。1 刻みで向きが変わったときの跳ねを抑える
const TELEPORT := 1.0  ## 1 刻みでこれより動いたら瞬間移動とみなす（m）
const TIP_LENGTH := 0.1  ## 骨 1 本だけの列の長さ（m）


class Chain:
	var bones: PackedInt32Array = []  ## 根元から
	var parent: int
	var origin: Vector3  ## 付け根の、基準の位置（Skeleton から見た）
	var length: float
	var spring: float
	var damping: float
	var tilt: Vector3  ## 先の水平のずれ ÷ 長さ（ワールド）
	var speed: Vector3
	var point_velocity: Vector3  ## 向き直りで付け根が動く速さ


var _skeleton: Skeleton3D
var _chains: Array[Chain] = []
var _last: Transform3D
var _last_velocity: Vector3
var _fresh: bool = true


func _init(skeleton: Skeleton3D, rows: Array) -> void:
	_skeleton = skeleton
	for row: Dictionary in rows:
		var chain := _build(row)
		if chain != null:
			_chains.append(chain)


func get_bones() -> PackedInt32Array:
	var bones := PackedInt32Array()
	for chain: Chain in _chains:
		bones.append_array(chain.bones)
	return bones


## AnimDriver がクリップの姿勢を入れた後に毎回呼ぶ。travel は体の移動の加減速を数える割合。
func apply(delta: float, travel: float) -> void:
	if _chains.is_empty() or delta <= 0.0:
		return
	var body := _skeleton.global_transform.orthonormalized()
	if _fresh or body.origin.distance_to(_last.origin) > TELEPORT:
		_fresh = false
		_last = body
		_last_velocity = Vector3.ZERO
		for chain: Chain in _chains:
			chain.tilt = Vector3.ZERO
			chain.speed = Vector3.ZERO
			chain.point_velocity = Vector3.ZERO
	var velocity := (body.origin - _last.origin) / delta
	velocity.y = 0.0
	var turn := Vector3.UP * (_last.basis.z.signed_angle_to(body.basis.z, Vector3.UP) / delta)
	var acceleration := (velocity - _last_velocity) / delta * travel
	_last = body
	_last_velocity = velocity
	var parents: Dictionary[int, Quaternion] = {}
	for chain: Chain in _chains:
		if not parents.has(chain.parent):
			parents[chain.parent] = _skeleton.get_bone_global_pose(chain.parent).basis.get_rotation_quaternion()
	var to_body := body.basis.inverse()
	for chain: Chain in _chains:
		var point := turn.cross(body.basis * chain.origin)
		var push := acceleration + (point - chain.point_velocity) / delta
		chain.point_velocity = point
		chain.speed += (-chain.tilt * chain.spring - chain.speed * chain.damping
				- push.limit_length(MAX_ACCELERATION) / chain.length) * delta
		chain.tilt += chain.speed * delta
		_bend(chain, to_body * chain.tilt, parents[chain.parent])


## tilt（Skeleton から見た水平の向き）へ、列をしなわせる。
func _bend(chain: Chain, tilt: Vector3, parent: Quaternion) -> void:
	if tilt.z * chain.origin.z < 0.0:
		tilt.z *= INWARD
	if tilt.x * chain.origin.x < 0.0 and absf(chain.origin.x) > absf(chain.origin.z):
		tilt.x *= INWARD
	tilt.y = 0.0
	var amount := tilt.length()
	if amount < 0.001:
		return
	var original := parent
	var rotations: Array[Quaternion] = []
	# 垂れているほど大きく、水平に近い列にはほとんど足さない。だから付け根より上へは行かない。
	var hang := 1.0
	for bone: int in chain.bones:
		original *= _skeleton.get_bone_pose_rotation(bone)
		rotations.append(original)
		hang = minf(hang, clampf(-(original * Vector3.UP).y, 0.0, 1.0))
	var angle := MAX_TILT * tanh(amount * SHARE / MAX_TILT) * hang
	if angle < 0.001:
		return
	var axis := Vector3.DOWN.cross(tilt / amount).normalized()
	var bent_parent := parent
	for i: int in chain.bones.size():
		var share := 1.0
		if chain.bones.size() > 1:
			share = ROOT_SHARE + (1.0 - ROOT_SHARE) * i / (chain.bones.size() - 1)
		var bent := Quaternion(axis, angle * share) * rotations[i]
		_skeleton.set_bone_pose_rotation(chain.bones[i], (bent_parent.inverse() * bent).normalized())
		bent_parent = bent


func _build(row: Dictionary) -> Chain:
	var root := _skeleton.find_bone(row["root"])
	var bone := _skeleton.find_bone(row["end"])
	var chain := Chain.new()
	while bone >= 0:
		chain.bones.insert(0, bone)
		if bone == root:
			break
		bone = _skeleton.get_bone_parent(bone)
	if root < 0 or bone != root:
		push_error("AnimSwayLayer: 揺れ骨の列 %s〜%s が骨格に無い" % [row["root"], row["end"]])
		return null
	chain.parent = _skeleton.get_bone_parent(root)
	chain.origin = _skeleton.get_bone_global_rest(root).origin
	chain.origin.y = 0.0
	# 最後の骨の長さは .glb に無い。1 つ手前と同じとみなす。
	var last := TIP_LENGTH
	for i: int in range(1, chain.bones.size()):
		last = _skeleton.get_bone_rest(chain.bones[i]).origin.length()
		chain.length += last
	chain.length += last
	chain.spring = SPRING * float(row.get("stiffness", 1.0)) + GRAVITY * float(row.get("gravity", 1.0)) / chain.length
	chain.damping = 2.0 * float(row.get("drag", 0.4)) * sqrt(chain.spring)
	return chain
