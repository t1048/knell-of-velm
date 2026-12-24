class_name SamplePart
extends Interactable
## 検証用の部屋の、使える物の見本の土台。部品の .glb を置き、当たりの箱を付ける。
## 本物を作るときの手本: 動くメッシュは物理補間を切る（主人公の手は補間されないので、切らないと物だけ遅れる）。
# STUB: WLD-3・WLD-4 … 本物の灯鐘・扉・梃子・拾い物ができたら、src/main/samples/ と test_room.tscn の Interactables の子を消す。


## part の .glb を置き、show にあるメッシュだけを見せる。空なら全部。
func _place(part: String, show_only: PackedStringArray = []) -> Node3D:
	var look := (load("res://assets/world/common/%s.glb" % part) as PackedScene).instantiate() as Node3D
	add_child(look)
	for mesh: Node in look.find_children("*", "MeshInstance3D", true, false):
		if not show_only.is_empty():
			(mesh as MeshInstance3D).visible = show_only.has(String(mesh.name))
	return look


func _find(look: Node3D, mesh: String) -> Node3D:
	return look.find_child(mesh, true, false) as Node3D


## 動くメッシュ。
func _find_moving(look: Node3D, mesh: String) -> Node3D:
	var node := _find(look, mesh)
	node.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	return node


## parent と一緒に動く当たり。layer は 1 = world、2 = world_low。
func _add_solid(parent: Node3D, box: Vector3, at: Vector3, layer: int = 1) -> CollisionShape3D:
	var body := StaticBody3D.new()
	body.collision_layer = layer
	body.collision_mask = 0
	body.set_meta(&"surface", &"stone")
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	(shape.shape as BoxShape3D).size = box
	shape.position = at
	body.add_child(shape)
	parent.add_child(body)
	return shape
