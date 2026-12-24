class_name IzelStatue
extends Node3D
## 撃破の後に残る塩の像（story.md 9.2、BossArena の relic）。体の消えた所・同じ向きに置かれる。
## 部品は背景の statue_choir.glb の中の 1 つ（tools/blender/world/README.md 7 章）。人の体と同じく +Z が正面なので、180 度回す。

const MESH := "statue_choir_d"
const RADIUS := 0.4
const HEIGHT := 2.0

@export var part: PackedScene  ## statue_choir の .glb


func _ready() -> void:
	WorldPart.copy_mesh(self, part, MESH).rotation.y = PI
	var form := CylinderShape3D.new()
	form.radius = RADIUS
	form.height = HEIGHT
	var shape := CollisionShape3D.new()
	shape.shape = form
	shape.position.y = HEIGHT * 0.5
	WorldPart.add_body(self, 1, &"stone").add_child(shape)
