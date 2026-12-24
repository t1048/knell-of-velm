class_name OldrenWarmUp
extends SaltWarmUp
## 沈王の 2 段階目の描き方を、区域に入った時に 1 度だけ使っておく: 布の下の頭、床の合図。
## 塩のかけらと輪は、イゼルの用意（SaltWarmUp）に入っている。

var head: Node3D  ## 布の下の頭（OldrenLook.BARE）


func _ready() -> void:
	super()
	var floor_sign := TollFloor.new()
	floor_sign.process_mode = Node.PROCESS_MODE_DISABLED
	var shown: Array[MeshInstance3D] = [floor_sign]
	for node: Node in [head] + head.find_children("*", "MeshInstance3D", true, false):
		if node is MeshInstance3D:
			var copy := MeshInstance3D.new()
			copy.mesh = (node as MeshInstance3D).mesh
			shown.append(copy)
	for thing: MeshInstance3D in shown:
		add_child(thing)
		thing.extra_cull_margin = 1.0
	floor_sign.start(1.0, 2.0, true, RingWave.DANGER)
	(floor_sign.material_override as ShaderMaterial).set_shader_parameter(&"life", 1.0)
