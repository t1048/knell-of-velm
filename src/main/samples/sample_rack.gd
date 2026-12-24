extends SamplePart
## 武器 4 つを試すための武器立て。検証用の部屋だけに置く。使うと 4 つとも手に入り、十字キー左右で持ち替えられる。
# STUB: REL … 納品前に、test_room.tscn の WeaponRack と一緒に消してよい。

const WEAPON_PATH := "res://assets/characters/weapons/%s.glb"
const APART := 0.42  ## 並べる間 m
const LEAN := 6.0  ## 横木へ立てかける傾き 度
const BAR := Vector3(1.9, 0.08, 0.08)  ## 支える横木
const BAR_HEIGHT := 0.62


func _ready() -> void:
	var ids := DataDB.get_ids(&"weapon")
	for index: int in ids.size():
		var weapon := (load(WEAPON_PATH % ids[index]) as PackedScene).instantiate() as Node3D
		add_child(weapon)
		var mesh := weapon.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
		weapon.position = Vector3((index - (ids.size() - 1) * 0.5) * APART, -mesh.get_aabb().position.y, 0.12)
		weapon.rotation_degrees.x = -LEAN
	_add_bar(BAR, Vector3(0.0, BAR_HEIGHT, -0.06))
	for side: float in [-0.5, 0.5]:
		_add_bar(Vector3(0.08, BAR_HEIGHT, 0.08), Vector3(side * BAR.x, BAR_HEIGHT * 0.5, -0.06))
	_add_solid(self, Vector3(BAR.x, 1.0, 0.3), Vector3(0.0, 0.5, 0.0), 2)


func _add_bar(size: Vector3, at: Vector3) -> void:
	var bar := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	bar.mesh = box
	bar.position = at
	add_child(bar)


func can_interact(_player: Player) -> bool:
	return GameState.get_owned_weapons().size() < DataDB.get_ids(&"weapon").size()


func interact(player: Player) -> void:
	super(player)
	for id: StringName in DataDB.get_ids(&"weapon"):
		if not GameState.get_owned_weapons().has(id):
			GameState.add_item(id)
