extends Node3D
## 整列したまま塩を被って動かない近衛（world.md 6 章 D-b）。敵ではなく、斬っても倒れず、ロックオンもできない。
## 本物の兵と見分けがつかないことが役目。原点は床、−Z が前。

const LOOK := &"risen_soldier"
const COLOR := 1  ## 近衛の色
const BODY := Vector2(0.32, 1.7)  ## 当たりの筒の半径と高さ m
const COARSE := 0.35  ## 動かないので、早く粗い形に替える（lod_bias）

@export var moment: float = 0.0  ## 止める姿勢。立っている動きの秒

@onready var _anim := $Visual as AnimDriver


func _ready() -> void:
	_anim.setup(LOOK)
	var swatch := _anim.find_child(EnemyLook.SWATCH, true, false) as MeshInstance3D
	var material := swatch.mesh.surface_get_material(COLOR % swatch.mesh.get_surface_count())
	for node: Node in _anim.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		if mesh == swatch:
			mesh.queue_free()
			continue
		mesh.set_surface_override_material(0, material)
		mesh.lod_bias = COARSE
	_anim.hold_pose(&"idle", moment)
	_freeze.call_deferred()
	var tube := CylinderShape3D.new()
	tube.radius = BODY.x
	tube.height = BODY.y
	var shape := CollisionShape3D.new()
	shape.shape = tube
	shape.position.y = BODY.y * 0.5
	WorldPart.add_body(self, 2, &"metal").add_child(shape)


## 姿勢が骨に入るのを 2 コマ待って止める。
func _freeze() -> void:
	for wait: int in 2:
		await get_tree().process_frame
	_anim.process_mode = Node.PROCESS_MODE_DISABLED
