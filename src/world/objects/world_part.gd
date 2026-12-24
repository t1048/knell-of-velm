class_name WorldPart
extends RefCounted
## 背景の部品（.glb）を、動かす物・壊す物として置くときの補助。扉・壁・霧・昇降機が使う。
## 部品の場面は @export で受け取り、_ready で呼ぶ（区域は裏のスレッドで組むため）。

const NAV_CELL := Vector2(0.15, 0.05)  ## tools/world/bake_nav.gd の CELL と同じ値にする
const NAV_LIFT := 0.1  ## 焼いたナビの面は、床からこれだけ上にある m
const WALKER := 0.45  ## 敵の体の半径 m（bake_nav.gd の agent_radius）
const PASSAGE := 0.75  ## 口の真ん中から、区域のナビの縁まで m


## part を parent の子に置き、show_only にあるメッシュだけを見せる。空なら全部。kit を渡すと、石と板の材質をそれに替える。
static func place(parent: Node3D, part: PackedScene, show_only: PackedStringArray = [], kit: Material = null) -> Node3D:
	var look := part.instantiate() as Node3D
	parent.add_child(look)
	for node: Node in look.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		if not show_only.is_empty():
			mesh.visible = show_only.has(String(mesh.name))
		if kit != null and _get_material(mesh).resource_name == "kit":
			mesh.material_override = kit
	return look


static func find(look: Node3D, mesh_name: String) -> MeshInstance3D:
	return look.find_child(mesh_name, true, false) as MeshInstance3D


## 手で動かすメッシュ。主人公の手は補間されないので、物の側も補間を切る（architecture.md 4.7）。
static func find_moving(look: Node3D, mesh_name: String) -> MeshInstance3D:
	var mesh := find(look, mesh_name)
	mesh.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	return mesh


## 材質を複製して付け替え、値を変えられるようにする。
static func own_material(mesh: MeshInstance3D) -> ShaderMaterial:
	var material := _get_material(mesh).duplicate() as ShaderMaterial
	mesh.set_surface_override_material(0, material)
	return material


## 部品の中の 1 つのメッシュだけを、part の場面から取り出して parent の子に置く。
static func copy_mesh(parent: Node3D, part: PackedScene, mesh_name: String) -> MeshInstance3D:
	var mesh := MeshInstance3D.new()
	mesh.name = mesh_name
	mesh.mesh = PartBatch.find_mesh(part, mesh_name)
	parent.add_child(mesh)
	return mesh


## 動かない当たり。layer はビット（1 = world、2 = world_low、256 = arena_wall）。
static func add_body(parent: Node3D, layer: int, surface: StringName) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.collision_layer = layer
	body.collision_mask = 0
	body.set_meta(&"surface", surface)
	parent.add_child(body)
	return body


static func add_box(body: CollisionObject3D, size: Vector3, at: Vector3, yaw: float = 0.0) -> CollisionShape3D:
	var box := BoxShape3D.new()
	box.size = size
	var shape := CollisionShape3D.new()
	shape.shape = box
	shape.position = at
	shape.rotation.y = yaw
	body.add_child(shape)
	return shape


## 扉や壊れる壁の口の床に、敵の道（ナビの面）を足す。閉じている間は enabled を false にする。
## 区域のナビは、口の所だけ切っておく（部屋の表の cuts。src/world/levels/README.md）。
## NavigationLink3D は使わない。口の途中で道を引き直すと、始めの点へ戻ろうとして、敵が行き来する。
static func add_passage(parent: Node3D, width: float) -> NavigationRegion3D:
	var half := width * 0.5 - WALKER
	var mesh := NavigationMesh.new()
	mesh.cell_size = NAV_CELL.x
	mesh.cell_height = NAV_CELL.y
	mesh.vertices = PackedVector3Array([Vector3(-half, NAV_LIFT, -PASSAGE), Vector3(half, NAV_LIFT, -PASSAGE),
			Vector3(half, NAV_LIFT, PASSAGE), Vector3(-half, NAV_LIFT, PASSAGE)])
	mesh.add_polygon(PackedInt32Array([0, 1, 2, 3]))
	var region := NavigationRegion3D.new()
	region.navigation_mesh = mesh
	region.enabled = false
	parent.add_child(region)
	return region


## 箱の中に、生きている主人公か敵がいるか。
static func has_actor(from: Node3D, size: Vector3, at: Transform3D) -> bool:
	var box := BoxShape3D.new()
	box.size = size
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = box
	query.transform = at
	query.collision_mask = BodyProbe.ACTOR_MASK
	return not from.get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty()


static func shake(kind: StringName) -> void:
	var feel := DataDB.get_feel(kind)
	Game.get_camera().shake(feel.shake.x, feel.shake.y)
	InputDevice.vibrate(feel.rumble.x, feel.rumble.y, feel.rumble_time)


static func _get_material(mesh: MeshInstance3D) -> Material:
	return mesh.get_active_material(0)
