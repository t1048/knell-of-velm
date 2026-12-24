class_name FxEffect
extends Node3D
## 効果 1 つ分。Fx のプールが使い回す（architecture.md 5.11）。シーンは src/fx/effects/<ID>.tscn。
## 子に置ける物: GPUParticles3D（散る粒）、MeshInstance3D（シェーダーの instance uniform progress が 0→1 で動く）、
## OmniLight3D（だんだん消える光）。ノードの +Y が、効果の向き。

@export var pool_size: int = 3  ## 同時に出る数の上限。超えたら、いちばん古い物を使い直す
@export var seconds: float = 0.5  ## 全部が消えるまで

var _age: float = 0.0
var _hold: float = 0.0  ## 出し続ける秒。0 なら 1 度だけ
var _target: Node3D  ## ついていく相手
var _follows: bool = false
var _offset: Vector3
var _particles: Array[GPUParticles3D] = []
var _quads: Array[MeshInstance3D] = []
var _lights: Dictionary[OmniLight3D, float] = {}  ## 光 → 始めの強さ


func _ready() -> void:
	# 出す所へ跳ぶので、前の場所との間を補間させない。
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	for child: Node in get_children():
		if child is GPUParticles3D:
			_particles.append(child)
		elif child is MeshInstance3D:
			_quads.append(child)
		elif child is OmniLight3D:
			_lights[child as OmniLight3D] = (child as OmniLight3D).light_energy
	stop()


## target を渡すとついていく。hold 秒は出し続ける。
func play(at: Vector3, direction: Vector3, size: float, target: Node3D = null, hold: float = 0.0) -> void:
	var up := direction.normalized() if direction.length_squared() > 0.0001 else Vector3.UP
	var side := up.cross(Vector3.RIGHT if absf(up.x) < 0.9 else Vector3.UP).normalized()
	global_transform = Transform3D(Basis(side, up, side.cross(up)).scaled(Vector3.ONE * size), at)
	_age = 0.0
	_hold = hold
	_target = target
	_follows = target != null
	if _follows:
		_offset = at - target.get_global_transform_interpolated().origin
	show()
	set_process(true)
	for particles: GPUParticles3D in _particles:
		particles.one_shot = hold <= 0.0
		particles.restart()
	_show_progress(0.0)


func stop() -> void:
	for particles: GPUParticles3D in _particles:
		particles.emitting = false
	_target = null
	_follows = false
	hide()
	set_process(false)


func is_playing() -> bool:
	return visible


func get_age() -> float:
	return _age


func is_following(target: Node3D) -> bool:
	return _follows and is_instance_valid(_target) and _target == target


func _process(delta: float) -> void:
	_age += delta
	if _follows and not _is_target_alive() or _age >= seconds + _hold:
		stop()
		return
	if _follows:
		global_position = _target.get_global_transform_interpolated().origin + _offset
	if _hold > 0.0 and _age >= _hold:
		for particles: GPUParticles3D in _particles:
			particles.emitting = false
	_show_progress(_age / (seconds + _hold))


func _is_target_alive() -> bool:
	if not is_instance_valid(_target) or not _target.is_inside_tree():
		return false
	return not _target is ActorBase or (_target as ActorBase).is_alive()


func _show_progress(progress: float) -> void:
	for quad: MeshInstance3D in _quads:
		quad.set_instance_shader_parameter(&"progress", progress)
	for light: OmniLight3D in _lights:
		light.light_energy = _lights[light] * (1.0 - progress) * (1.0 - progress)
