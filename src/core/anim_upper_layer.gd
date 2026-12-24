class_name AnimUpperLayer
extends RefCounted
## 上半身だけの重ね（ガード・飲む・武器の付け替え）。AnimDriver が姿勢を決めた直後に、背骨から先の骨へ上書きする。
## 胸から先は重ねるクリップの腰の向きに合わせる。脚が走っていても、盾の向きは揺れない。
## 腰とのねじれは背骨の節に等分する（根元 1 節に集めると、腰の小物が体から離れて見える）。

const HIPS := &"Hips"
const SPINE := &"Spine"  ## ここから先を重ねる
const SPINE_CHAIN: Array[StringName] = [&"Spine", &"Chest", &"UpperChest"]  ## ねじれを分ける節。根元から順
const FADE := 0.12  ## 重ね始め・外し・重ねるクリップの切り替えにかける秒

var _skeleton: Skeleton3D
var _player: AnimationPlayer
var _prefix: String  ## トラックのパスの、骨の名前の前まで
var _hips: int = -1
var _bones: PackedInt32Array = []  ## 先頭が背骨の根元
var _chain: PackedInt32Array = []  ## _bones のうち SPINE_CHAIN にある骨。根元から順
var _tracks: Dictionary[StringName, PackedInt32Array] = {}  ## クリップ → 骨ごとの回転のトラック
var _hips_paths: Array[int] = []  ## 腰から根元までの骨

var _clip: StringName
var _animation: Animation
var _time: float = 0.0
var _rate: float = 1.0
var _target: float = 0.0
var _weight: float = 0.0
var _pose: Array[Quaternion] = []  ## 最後に重ねた姿勢
var _from: Array[Quaternion] = []  ## クリップを切り替えたときの姿勢
var _switch: float = 0.0


## skip は揺れ骨。下の動きに焼いた揺れをそのまま使う。
func _init(skeleton: Skeleton3D, player: AnimationPlayer, skip: PackedInt32Array) -> void:
	_skeleton = skeleton
	_player = player
	_prefix = "%s:" % player.get_node(player.root_node).get_path_to(skeleton)
	_hips = skeleton.find_bone(HIPS)
	var bone := _hips
	while bone >= 0:
		_hips_paths.push_front(bone)
		bone = skeleton.get_bone_parent(bone)
	_collect(skeleton.find_bone(SPINE), skip)
	for id: StringName in SPINE_CHAIN:
		var spine := skeleton.find_bone(id)
		if _bones.has(spine):
			_chain.append(spine)
	_pose.resize(_bones.size())
	_from.resize(_bones.size())


func set_target(clip: StringName, weight: float, row: Dictionary) -> void:
	_target = clampf(weight, 0.0, 1.0)
	if _target <= 0.0 or clip == _clip and _weight > 0.0:
		return
	if _weight > 0.0:
		_from = _pose.duplicate()
		_switch = 1.0
	_clip = clip
	_animation = _player.get_animation(clip)
	_time = 0.0
	_rate = _animation.length / float(row.get("length", _animation.length)) if row.get("loop", false) else 1.0


## 次の set_target が同じクリップでも、始めから動かす。
func restart() -> void:
	_clip = &""


func apply(delta: float) -> void:
	_weight = move_toward(_weight, _target, delta / FADE)
	if _weight <= 0.0 or _bones.is_empty():
		_switch = 0.0
		return
	_time += delta * _rate
	_time = fposmod(_time, _animation.length) if _animation.loop_mode != Animation.LOOP_NONE \
			else minf(_time, _animation.length)
	_switch = move_toward(_switch, 0.0, delta / FADE)
	var tracks := _find_tracks()
	# 重ねるクリップの腰の向き（Skeleton から見た）。
	var wanted := Quaternion.IDENTITY
	for i: int in _hips_paths.size():
		wanted *= _sample(tracks[i], _hips_paths[i])
	var current := _skeleton.get_bone_global_pose(_hips).basis.get_rotation_quaternion()
	# 今の腰から見た、合わせる向きまでのねじれ。1 節の分ずつ、その節より下の向き（below）を通して掛ける。
	var share := Quaternion.IDENTITY.slerp((current.inverse() * wanted).normalized(), 1.0 / maxi(_chain.size(), 1))
	var below := Quaternion.IDENTITY
	for i: int in _bones.size():
		var bone := _bones[i]
		var pose := _sample(tracks[_hips_paths.size() + i], bone)
		if _chain.has(bone):
			var turned := (below.inverse() * share * below * pose).normalized()
			below = (below * pose).normalized()
			pose = turned
		if _switch > 0.0:
			pose = pose.slerp(_from[i], smoothstep(0.0, 1.0, _switch))
		_pose[i] = pose
		_skeleton.set_bone_pose_rotation(bone,
				_skeleton.get_bone_pose_rotation(bone).slerp(pose, smoothstep(0.0, 1.0, _weight)))


func _sample(track: int, bone: int) -> Quaternion:
	# 動かない骨のトラックは取り込みで消える。そのときは基準の姿勢。
	if track < 0:
		return _skeleton.get_bone_rest(bone).basis.get_rotation_quaternion()
	return _animation.rotation_track_interpolate(track, _time)


func _find_tracks() -> PackedInt32Array:
	if not _tracks.has(_clip):
		var tracks := PackedInt32Array()
		for bone: int in _hips_paths + Array(_bones):
			tracks.append(_animation.find_track(
					NodePath(_prefix + _skeleton.get_bone_name(bone)), Animation.TYPE_ROTATION_3D))
		_tracks[_clip] = tracks
	return _tracks[_clip]


func _collect(bone: int, skip: PackedInt32Array) -> void:
	if bone < 0 or skip.has(bone):
		return
	_bones.append(bone)
	for child: int in _skeleton.get_bone_children(bone):
		_collect(child, skip)
