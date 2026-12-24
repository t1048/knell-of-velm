class_name KillZone
extends Area3D
## 落下死の領域（architecture.md 5.9）。区域の Zones に置き、CollisionShape3D を子に付ける。入った人も敵も死ぬ。
## 上の面は、落ちる縁の 1.5 m ほど下にする。入った所でカメラは下りるのをやめ、縁を越えて、落ちていく体を真上近くから見下ろす。
## water を入れると、water_y の高さで飛沫が上がり、体はゆっくり沈む。水の下 6 m までを領域に含める。
## 響き溜まりは、ここでなく SafeGround の床（縁の手前）に出る。

const LAYER := 1 << 7  ## 物理レイヤー 8（trigger）
const MASK := 0b1100  ## 主人公と敵の体
const SINK := 1.2  ## 水の中で沈む速さ m/s
const DRAG := 90.0  ## 水に入ってから、その速さになるまでの減速 m/s²
const SPLASH := 2.8  ## 飛沫の大きさ
const EYE_STOP := 0.09  ## カメラが止まる早さ。落ちる速さ × これ だけ下がって止まる 秒
const EYE_TURN := 0.22  ## 落ちる体のほうへ向く早さ 秒
const EYE_FLOOR := 1.0  ## 止まったカメラと床の間 m
const EYE_PITCH := deg_to_rad(-80.0)  ## これより下は向かない
const EYE_NEAR := 1.3  ## 体の真上から、水平にこれだけ離れた所まで寄る m。離れていると、縁の床に隠れる
const EYE_GLIDE := 0.28  ## 寄る早さ 秒
const EYE_WALL := 0.4  ## 寄る先の壁との間 m
const CHEST := 0.9

@export var water: bool = false  ## 深い水
@export var water_y: float = -0.3  ## 水面の高さ（区域の座標の y）

var _wet: Array = []  ## 水面を越えた体
var _falling: Array = []  ## 中にいる体。消えることがあるので型を付けない
var _eye: Node3D  ## カメラの代わりの目。主人公が落ちている間だけある
var _eye_speed: float = 0.0
var _eye_low: float = -INF
var _eye_goal: Vector3  ## 寄る先。高さは使わない
var _player: Player


func _init() -> void:
	collision_layer = LAYER
	collision_mask = MASK


func _ready() -> void:
	# 知らせの途中では当たりを変えられないので、後回しにする。
	body_entered.connect(func(body: Node3D) -> void: _take.call_deferred(body))
	body_exited.connect(_let_go)
	Events.player_spawned.connect(func(_who: Player) -> void: _release_camera())
	set_process(false)
	set_physics_process(false)


## 区域ごと外されるとき。残すと、カメラが次の区域でゆっくり移ってくる。
func _exit_tree() -> void:
	_release_camera()


func _take(body: Node3D) -> void:
	var actor := body as ActorBase
	if actor == null or not overlaps_body(actor):
		return
	_falling.append(actor)
	set_physics_process(true)
	if actor is Player:
		AudioManager.play_sfx(&"fall_death")
		_watch(actor as Player)
		(actor as Player).kill()
	elif actor is EnemyBase:
		(actor as EnemyBase).kill()


## 倒れた敵は当たりが消えるので、領域の中にいても出たと知らされる。沈み切るまで離さない。
func _let_go(body: Node3D) -> void:
	if body is EnemyBase and not (body as EnemyBase).is_alive():
		return
	_falling.erase(body)
	_wet.erase(body)


## 休息で戻ったか、処理を止めた敵か。
func _is_put_back(body: Node3D) -> bool:
	return body is EnemyBase and ((body as EnemyBase).is_alive() or (body as EnemyBase).is_resting())


# --- 水 ---

func _physics_process(delta: float) -> void:
	for body: Variant in _falling.duplicate():
		if not is_instance_valid(body) or _is_put_back(body):
			_falling.erase(body)
			_wet.erase(body)
			continue
		var actor := body as ActorBase
		if not water or actor.global_position.y > water_y:
			continue
		if not _wet.has(actor):
			_wet.append(actor)
			_splash(actor)
		# 次の動きの前に落ちる速さを抑える。横の勢いも消す。
		actor.velocity.y = move_toward(actor.velocity.y, -SINK, DRAG * delta)
		actor.velocity.x *= 0.9
		actor.velocity.z *= 0.9
	if _falling.is_empty():
		set_physics_process(false)


func _splash(actor: ActorBase) -> void:
	var at := Vector3(actor.global_position.x, water_y, actor.global_position.z)
	Fx.spawn_sized(&"splash", at, Vector3.UP, SPLASH)
	Fx.spawn_sized(&"splash", at + Vector3.UP * 0.1, Vector3.UP, SPLASH * 0.55)


# --- カメラ ---

func _watch(player: Player) -> void:
	var camera := Game.get_camera()
	if camera == null or _eye != null:
		return
	_player = player
	_eye = Node3D.new()
	_eye.top_level = true
	_eye.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(_eye)
	_eye.global_transform = camera.get_camera().global_transform.orthonormalized()
	_eye_speed = minf(player.velocity.y, 0.0)
	var at := _eye.global_position
	var hit := get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(at, at + Vector3.DOWN * 6.0, 0b1))
	_eye_low = minf((hit["position"] as Vector3).y + EYE_FLOOR, at.y) if not hit.is_empty() else -INF
	_eye_goal = _find_goal(at, player.global_position)
	camera.set_override(_eye, 0.0)
	set_process(true)


## 落ちる体の手前の上。間に壁があれば、その手前まで。
func _find_goal(from: Vector3, body: Vector3) -> Vector3:
	var gap := Vector3(body.x - from.x, 0.0, body.z - from.z)
	var way := gap.normalized() * maxf(gap.length() - EYE_NEAR, 0.0)
	if way == Vector3.ZERO:
		return from
	var hit := get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(from, from + way + way.normalized() * EYE_WALL, 0b1))
	if hit.is_empty():
		return from + way
	return from + way.normalized() * maxf(from.distance_to(hit["position"]) - EYE_WALL, 0.0)


## 下りる動きは、急に止めずにすぐ落ち着かせる。
func _process(delta: float) -> void:
	if _eye == null or not is_instance_valid(_player):
		return
	var slow := exp(-delta / EYE_STOP)
	_eye.global_position.y = maxf(_eye.global_position.y + _eye_speed * EYE_STOP * (1.0 - slow), _eye_low)
	_eye_speed *= slow
	var glide := 1.0 - exp(-delta / EYE_GLIDE)
	_eye.global_position.x = lerpf(_eye.global_position.x, _eye_goal.x, glide)
	_eye.global_position.z = lerpf(_eye.global_position.z, _eye_goal.z, glide)
	var gap := _player.get_global_transform_interpolated().origin + Vector3.UP * CHEST - _eye.global_position
	var flat := Vector2(gap.x, gap.z).length()
	var now := _eye.global_rotation
	var yaw := atan2(-gap.x, -gap.z) if flat > 0.3 else now.y
	var pitch := maxf(atan2(gap.y, maxf(flat, 0.01)), EYE_PITCH)
	var turn := 1.0 - exp(-delta / EYE_TURN)
	_eye.global_rotation = Vector3(lerp_angle(now.x, pitch, turn), lerp_angle(now.y, yaw, turn), 0.0)


func _release_camera() -> void:
	if _eye == null:
		return
	var camera := Game.get_camera()
	if camera != null and camera.is_inside_tree():
		camera.set_override(null, 0.0)
	_eye.queue_free()
	_eye = null
	_player = null
	set_process(false)
