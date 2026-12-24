class_name BreakWall
extends Node3D
## 壊れる壁・石板（world.md 2・7・10 章）。壊すと印が立ち、もう戻らない。
## fragile が false（隠し部屋の壁・鐘技を教える石板）なら、響撃でだけ壊れ、武器で叩くと鈍い音がする。
## true なら、斬っても、回避やダッシュで突っ込んでも割れる。
## 手がかり: 近くにいる間、5 秒ごとに壁の奥で小鐘が鳴り、ひびが明るくなって、塩の粉がこぼれる。

signal broken

const ART := &"art_shockwave"
const HINT_RANGE := 7.0
const HINT_EVERY := 5.0
const GLOW := 1.0  ## いつものひびの光
const GLOW_FLARE := 2.2
const GLOW_FADE := 1.1  ## 明るくなった分が、約 1/3 になる秒
const SIZE := Vector3(2.0, 2.6, 0.5)
const RUSH := 0.55  ## 突っ込んだとみなす、壁の面からの距離 m
const STUBS: Array[int] = [1, 9]  ## 割れた後も、口の角に残る破片
const LIE := 5.0  ## 破片が床に残る秒
const SINK := 1.2
const GRAVITY := 14.0
const HALF := 0.15  ## 破片の厚みの半分

@export var part: PackedScene  ## wall_crack_2 の .glb
@export var flag_id: StringName  ## 壊した印。&"a.secret.salt_ossuary" など
@export var fragile: bool = false
@export var kit: Material  ## 区域の材質

var _look: Node3D
var _cracks: ShaderMaterial
var _body: StaticBody3D
var _passage: NavigationRegion3D  ## 敵の道。割れた後だけある
var _wait: float = 1.0
var _flare: float = 0.0
var _shards: Array[Shard] = []
var _age: float = 0.0


## 飛ぶ破片 1 つ。当たりは無い。
class Shard:
	var mesh: MeshInstance3D
	var velocity: Vector3
	var axis: Vector3
	var spin: float

	func step(delta: float) -> void:
		velocity.y -= GRAVITY * delta
		mesh.position += velocity * delta
		mesh.rotate(axis, spin * delta)
		if mesh.position.y < HALF and velocity.y < 0.0:
			mesh.position.y = HALF
			velocity = Vector3(velocity.x * 0.45, -velocity.y * 0.22, velocity.z * 0.45)
			spin *= 0.35


func _ready() -> void:
	if not ProgressData.is_flag(flag_id):
		push_error("BreakWall %s: 印の形が違う: %s" % [name, flag_id])
	_passage = WorldPart.add_passage(self, SIZE.x)
	_passage.enabled = is_broken()
	_look = WorldPart.place(self, part, [], kit)
	for node: Node in _look.find_children("*_shard_*", "MeshInstance3D", true, false):
		(node as MeshInstance3D).hide()
	if is_broken():
		_show_open()
		set_process(false)
		set_physics_process(false)
		return
	_cracks = WorldPart.own_material(WorldPart.find(_look, "wall_crack_2_a_marks"))
	_body = WorldPart.add_body(self, 1, &"stone")
	WorldPart.add_box(_body, SIZE, Vector3.UP * SIZE.y * 0.5)
	var hurt := Hurtbox.new()
	hurt.collision_layer = Hitbox.ENEMY_HURT_MASK
	hurt.receiver = self
	WorldPart.add_box(hurt, SIZE, Vector3.UP * SIZE.y * 0.5)
	_body.add_child(hurt)  # 当たりの体の子にする。壁の向こうの相手とみなされない（Hitbox）
	set_physics_process(fragile)


func is_broken() -> bool:
	return GameState.has_flag(flag_id)


## 攻撃を受けた（Hurtbox から）。
func receive_hit(hit: HitData) -> HitResult:
	var result := HitResult.new()
	result.outcome = Defs.Outcome.BLOCKED
	var from := hit.attacker.global_position if is_instance_valid(hit.attacker) else hit.position
	if hit.move_id == ART:
		take_shockwave(from)
	elif fragile:
		shatter(from)
	elif not is_broken():
		AudioManager.play_sfx_at(&"wall_dull", hit.position)
		Fx.spawn_sized(&"salt_burst", hit.position, -hit.direction + Vector3.UP * 0.4, 0.8)
		WorldPart.shake(&"wall_dull")
	return result


## 響撃を受けた。from は撃った人の位置。
func take_shockwave(from: Vector3) -> void:
	shatter(from)


## 割れる。破片は from と反対の側へ飛ぶ。
func shatter(from: Vector3) -> void:
	if is_broken():
		return
	GameState.set_flag(flag_id)
	SaveManager.request_autosave()
	AudioManager.play_sfx_at(&"wall_break", global_position + Vector3.UP * 1.3)
	WorldPart.shake(&"wall_break")
	var way := -1.0 if to_local(from).z >= 0.0 else 1.0
	for height: float in [0.5, 1.3, 2.1]:
		Fx.spawn_sized(&"salt_burst", to_global(Vector3(0, height, 0)), global_basis.z * way + Vector3.UP * 0.3, 3.0)
	Fx.spawn_sized(&"dust", to_global(Vector3(0, 0.1, way * 0.5)), Vector3.UP, 3.0)
	_body.collision_layer = 0  # この刻みから通れる
	_body.queue_free()
	_passage.enabled = true
	_show_open()
	_throw(way)
	set_physics_process(false)
	broken.emit()


# --- 中身 ---

## 壊れた後の形: 角の破片だけが残る。
func _show_open() -> void:
	WorldPart.find(_look, "wall_crack_2_a").hide()
	for index: int in STUBS:
		WorldPart.find(_look, "wall_crack_2_shard_%d" % index).show()


## 高い所の破片ほど遠くへ飛ぶ。乱数を使わず、番号で散らす。
func _throw(way: float) -> void:
	for node: Node in _look.find_children("*_shard_*", "MeshInstance3D", true, false):
		var index := String(node.name).get_slice("_shard_", 1).to_int()
		if STUBS.has(index):
			continue
		var shard := Shard.new()
		shard.mesh = node as MeshInstance3D
		shard.mesh.show()
		shard.mesh.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		var spread := fmod(index * 0.37, 1.0)
		shard.velocity = Vector3(shard.mesh.position.x * 1.6, 0.6 + 1.8 * spread, way * (1.6 + 1.1 * shard.mesh.position.y + spread))
		shard.axis = Vector3(1.0, spread - 0.5, 0.6 - spread).normalized()
		shard.spin = way * (4.0 + 5.0 * spread)
		_shards.append(shard)


func _process(delta: float) -> void:
	if not is_broken():
		_hint(delta)
		return
	_age += delta
	for shard: Shard in _shards:
		if _age < LIE:
			shard.step(delta)
		else:
			shard.mesh.position.y -= 0.5 * delta / SINK
	if _age > LIE + SINK:
		for shard: Shard in _shards:
			shard.mesh.queue_free()
		_shards.clear()
		set_process(false)


func _hint(delta: float) -> void:
	_flare *= exp(-delta / GLOW_FADE)
	_cracks.set_shader_parameter(&"glow", GLOW + GLOW_FLARE * _flare)
	var player := Game.get_player()
	if player == null or player.global_position.distance_to(global_position) > HINT_RANGE:
		return
	_wait -= delta
	if _wait > 0.0 or Game.get_mode() != Game.Mode.PLAYING:
		return
	_wait = HINT_EVERY
	_flare = 1.0
	AudioManager.play_sfx_at(&"wall_hint", global_position + Vector3.UP * 1.3)
	var side := 1.0 if to_local(player.global_position).z >= 0.0 else -1.0
	Fx.spawn_sized(&"salt_burst", to_global(Vector3(0.1, 0.9, 0.25 * side)), global_basis.z * side + Vector3.DOWN * 0.5, 0.4)


## 回避かダッシュで突っ込まれたら割れる。ぶつかって止まる前の、手前で調べる。
func _physics_process(_delta: float) -> void:
	var player := Game.get_player()
	if player == null:
		return
	var at := to_local(player.global_position)
	if absf(at.x) > SIZE.x * 0.5 or at.y < -0.5 or at.y > SIZE.y or absf(at.z) > SIZE.z * 0.5 + RUSH:
		return
	var into := -signf(at.z) * global_basis.z.dot(player.velocity)
	var rushing := player.get_state() == Player.DODGE or player.get_move_speed() > DataDB.get_player().run_speed * 1.1
	if rushing and into > 1.0:
		shatter(player.global_position)
