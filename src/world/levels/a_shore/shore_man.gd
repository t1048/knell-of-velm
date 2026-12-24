class_name ShoreMan
extends Node3D
## 浜の人（story.md 4.3 の eda_02・eda_06）。海を向いて立つ潮起きの民。敵ではない。
## 向き直らず、襲わず、ロックオンの相手にも、残響にもならない。斬られると、体の揺れがしばらく止まるだけ。
## 原点は砂の上、−Z が前。結末の場面は、グループ shore_man で探せる。

const LOOK := &"risen_folk"
const GROUP := &"shore_man"
const OPTIONAL: PackedStringArray = ["Hood", "Creel", "Salt", "Shawl", "Skirt"]
const WEAR: PackedStringArray = ["Creel", "Salt"]  ## 魚籠と塩。ほかの民には無い組にはしない（同じ岸の人）
const COLOR := 1
const PACE := 0.7  ## 揺れの速さ。敵の民より遅い
const BODY := Vector2(0.3, 1.6)  ## 当たりの筒の半径と高さ m
const STILL := 2.0  ## 斬られて、揺れが止まる秒
const NEAR := 45.0  ## これより遠ければ、動きを止める m

var _still: float = 0.0

@onready var _anim := $Visual as AnimDriver


func _ready() -> void:
	add_to_group(GROUP)
	_anim.setup(LOOK)
	_dress()
	_anim.play_loop(&"idle", PACE, 0.0)
	var tube := CylinderShape3D.new()
	tube.radius = BODY.x
	tube.height = BODY.y
	var hurt := Hurtbox.new()
	hurt.collision_layer = Hitbox.ENEMY_HURT_MASK
	hurt.receiver = self
	for body: CollisionObject3D in [WorldPart.add_body(self, 2, &"stone"), hurt]:
		var shape := CollisionShape3D.new()
		shape.shape = tube
		shape.position.y = BODY.y * 0.5
		body.add_child(shape)
	add_child(hurt)


## 刃は素通りする。音も火花も出ない（エダと同じ）。
func receive_hit(_hit: HitData) -> HitResult:
	_still = STILL
	return HitResult.new()


func _physics_process(delta: float) -> void:
	_still = maxf(_still - delta, 0.0)
	var player := Game.get_player()
	var far := player == null or player.global_position.distance_to(global_position) > NEAR
	_anim.process_mode = Node.PROCESS_MODE_DISABLED if far else Node.PROCESS_MODE_INHERIT
	_anim.play_loop(&"idle", 0.0 if _still > 0.0 else PACE)


func _dress() -> void:
	var swatch := _anim.find_child("Colors", true, false) as MeshInstance3D
	var material := swatch.mesh.surface_get_material(COLOR % swatch.mesh.get_surface_count())
	for node: Node in _anim.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		if mesh == swatch or OPTIONAL.has(String(mesh.name)) and not WEAR.has(String(mesh.name)):
			mesh.queue_free()
		else:
			mesh.set_surface_override_material(0, material)
