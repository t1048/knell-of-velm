class_name WaterFeet
extends Node
## 水に入った人の足もと: 1 歩ごとに輪としぶき、立っている間も時々小さな輪。Fx の子。
## 水かどうかは、足もとの当たりの meta「water_y」（海面の高さ。build_level.gd が付ける）より床が低いかで見る。
## meta が無く、材質だけが「water」の床では、床の DEPTH 上を水面とみなす。
## 渡し守ガルムは自分の水（GarumWater）を持つので、ボスには付けない。

const RIPPLE := &"ripple"
const WADE := &"wade"
const FOOT := &"foot"
const FEET: Dictionary[String, StringName] = {"L": &"LeftFoot", "R": &"RightFoot"}
const FLOOR_MASK := 0b11
const DEPTH := 0.3  ## 浅瀬の深さ m（world.md 11 章）
const SHALLOWEST := 0.03  ## これより浅い所では出さない m
const LIFT := 0.02  ## 輪を水面から浮かせる m
const FULL_SPEED := 5.0  ## この速さで、しぶきがいちばん大きくなる m/秒
const IDLE_BEAT := 0.9  ## 立ち止まっている間の輪の間隔 秒
const FAR := 28.0  ## カメラからこれより遠い人には出さない m

var _idle: float = 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE
	get_tree().node_added.connect(_on_node_added)


func _process(delta: float) -> void:
	_idle -= delta
	if _idle > 0.0:
		return
	_idle = IDLE_BEAT
	var player := Game.get_player()
	if player != null and player.is_alive():
		var surface := _find_surface(player, player.global_position)
		if surface.is_finite():
			Fx.spawn_sized(RIPPLE, surface, Vector3.UP, 0.6)


func _on_node_added(node: Node) -> void:
	var anim := node as AnimDriver
	if anim == null or not anim.get_parent() is ActorBase or anim.get_parent() is BossBase:
		return
	var step := _on_action_event.bind(anim.get_parent())
	if not anim.action_event.is_connected(step):
		anim.action_event.connect(step)


func _on_action_event(event_name: StringName, value: String, actor: ActorBase) -> void:
	if event_name != FOOT:
		return
	var camera := actor.get_viewport().get_camera_3d()
	if camera == null or camera.global_position.distance_to(actor.global_position) > FAR:
		return
	var skeleton := actor.get_anim().get_skeleton()
	var bone := skeleton.find_bone(FEET.get(value, &"RightFoot")) if skeleton != null else -1
	var at := actor.global_position
	if bone >= 0:
		at = skeleton.global_transform * skeleton.get_bone_global_pose(bone).origin
	var surface := _find_surface(actor, Vector3(at.x, actor.global_position.y, at.z))
	if not surface.is_finite():
		return
	var speed := clampf(Vector2(actor.velocity.x, actor.velocity.z).length() / FULL_SPEED, 0.0, 1.0)
	Fx.spawn_sized(RIPPLE, surface, Vector3.UP, lerpf(0.6, 1.15, speed))
	if speed > 0.25:
		Fx.spawn_sized(WADE, surface, Vector3.UP + actor.velocity.normalized() * 0.25, lerpf(0.35, 0.8, speed))
	if actor is Player:
		_idle = IDLE_BEAT


## 足もとの水面。水に入っていなければ INF。
func _find_surface(actor: ActorBase, at: Vector3) -> Vector3:
	var from := at + Vector3.UP * 0.5
	var query := PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN, FLOOR_MASK, [actor.get_rid()])
	var ground := actor.get_world_3d().direct_space_state.intersect_ray(query)
	if ground.is_empty():
		return Vector3.INF
	var bed: float = (ground["position"] as Vector3).y
	var water := get_water_height(ground["collider"] as Object, bed)
	if water - bed < SHALLOWEST:
		return Vector3.INF
	return Vector3(at.x, water + LIFT, at.z)


## 床の当たり ground の、高さ bed の所にある水面の高さ。水が無ければ -INF。火が水で消えるかも、これで見る。
static func get_water_height(ground: Object, bed: float) -> float:
	if ground.has_meta(&"water_y"):
		return ground.get_meta(&"water_y")
	return bed + DEPTH if ground.get_meta(&"surface", &"stone") == &"water" else -INF
