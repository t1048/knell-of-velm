class_name EchoMotes
extends MultiMeshInstance3D
## 残響の粒（architecture.md 5.11）。倒した敵の体から浮いて、主人公の胸の小鐘へ流れ込む。倒れたときは、胸から響き溜まりへ落ちる。
## Fx の子に 1 つだけ。1 枚の MultiMesh で全部を描き、同時に LIMIT 粒まで。1 回は 1.5 秒以内に終わる。
## 粒の数と大きさは残響の数で決まる。戦いの間も敵の構えを隠さないように、粒は小さく、まとまった面を作らない。

const LIMIT := 200
const LOOK := "res://assets/fx/echo_mote.tres"
const CHEST_BONE := &"ChestBell1"
const CHEST := 1.25  ## 骨が無いときの、胸の高さ m
const COUNT := Vector2(5.0, 0.4)  ## 粒の数 = x × 残響の数 ^ y（民 20 で 17、鐘割り 160 で 38、ガルム 800 で 72）
const COUNTS := Vector2i(8, 72)
const SIZE := Vector2(0.05, 0.075)  ## 粒の幅 m。残響 20 と 1000 のとき
const FULL := Vector2(20.0, 1000.0)
const GATHER := Vector4(0.12, 0.45, 0.65, 0.9)  ## 待つ秒 最小・最大、飛ぶ秒 最小・最大
const SCATTER := Vector4(0.0, 0.35, 0.7, 1.05)
const FALL_SIZE := 0.7  ## 落ちる粒の大きさの倍率。1 か所から出て重なるので小さくする
const FAR := 30.0  ## これより遠い敵からは流れない m
const FAR_POOL := 14.0  ## 溜まりがこれより遠ければ、上へ散って消えるだけ m
const RING := 0.9  ## 足もとから昇るときの輪の半径 m
const REACH := 40.0  ## 描く範囲 m

var _motes: Array[Mote] = []
var _random := RandomNumberGenerator.new()


class Mote:
	var from: Vector3
	var lift: Vector3  ## 出てすぐ寄る方向
	var bend: Vector3  ## 着く前に回り込むずれ
	var wait: float
	var seconds: float
	var size: float
	var age: float = 0.0
	var at: Vector3
	var flock: Flock


## 1 度に出た粒のまとまり。
class Flock:
	var player: Player  ## 流れ込む相手。いなければ goal へ
	var goal: Vector3
	var falls: bool = false  ## 散って落ちる。初めが速い
	var feel: StringName  ## 初めの粒が着いた時の手応え
	var strength: float = 1.0


func _init() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	custom_aabb = AABB(Vector3.ONE * -REACH, Vector3.ONE * REACH * 2.0)


func _ready() -> void:
	var quad := QuadMesh.new()
	quad.material = load(LOOK)
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.use_colors = true
	multimesh.use_custom_data = true
	multimesh.mesh = quad
	multimesh.instance_count = LIMIT
	_rest()
	Events.enemy_died.connect(_on_enemy_died)
	Events.echo_pool_changed.connect(_on_echo_pool_changed)
	Events.player_spawned.connect(func(_player: Player) -> void: clear())


func clear() -> void:
	_motes.clear()
	_rest()


## from の点の並びから、player の胸へ。amount は残響の数。着くと feel の手応えを 1 回出す。
func gather(from: PackedVector3Array, player: Player, amount: int, feel: StringName = &"echo_in") -> void:
	if from.is_empty() or amount <= 0:
		return
	var flock := Flock.new()
	flock.player = player
	flock.goal = get_chest(player)
	flock.feel = feel
	flock.strength = lerpf(0.8, 1.3, _get_weight(amount))
	_add(from, amount, flock, GATHER)


## player の足もとの輪から、胸へ昇る。能力を高めた時など。
func rise(player: Player, amount: int, feel: StringName) -> void:
	gather(get_ring(player.global_position), player, amount, feel)


## 足もとの輪の点。
func get_ring(center: Vector3) -> PackedVector3Array:
	var points := PackedVector3Array()
	for index: int in 24:
		points.append(center + Vector3(RING, 0.05, 0.0).rotated(Vector3.UP, TAU * index / 24.0))
	return points


## 胸の小鐘の位置。
static func get_chest(player: Player) -> Vector3:
	var skeleton := player.get_anim().get_skeleton()
	var bone := skeleton.find_bone(CHEST_BONE) if skeleton != null else -1
	if bone < 0:
		return player.global_position + Vector3.UP * CHEST
	return skeleton.global_transform * skeleton.get_bone_global_pose(bone).origin


## 描き方の用意を、暗転の間に済ませる（Fx）。見えない大きさの粒を 1 つ置く。
func warm(at: Vector3) -> void:
	global_position = at
	_draw_mote(0, at, Vector3.ZERO, 0.001, 0.0)
	multimesh.visible_instance_count = 1
	show()


# --- 出来事 ---

func _on_enemy_died(enemy: EnemyBase, echoes: int) -> void:
	var player := Game.get_player()
	if player == null or not player.is_alive() or player.global_position.distance_to(enemy.global_position) > FAR:
		return
	gather(_get_body_points(enemy), player, echoes)


## 倒れて落とした。溜まりは「最後に立っていた安全な床」なので、落下死では、粒が縁の上へ戻って場所を教える。
func _on_echo_pool_changed(exists: bool) -> void:
	var player := Game.get_player()
	if not exists or player == null:
		return
	var pool := GameState.get_echo_pool()
	var chest := get_chest(player)
	var flock := Flock.new()
	flock.falls = true
	flock.goal = pool["position"] as Vector3 + Vector3.UP * 0.12
	if chest.distance_to(flock.goal) > FAR_POOL:
		flock.goal = chest + Vector3.UP * 1.6
	_add(PackedVector3Array([chest]), pool["amount"], flock, SCATTER)


# --- 中身 ---

func _get_weight(amount: int) -> float:
	return clampf(inverse_lerp(log(FULL.x), log(FULL.y), log(maxf(amount, 1.0))), 0.0, 1.0)


func _add(from: PackedVector3Array, amount: int, flock: Flock, times: Vector4) -> void:
	var count := clampi(roundi(COUNT.x * pow(amount, COUNT.y)), COUNTS.x, COUNTS.y)
	var size := lerpf(SIZE.x, SIZE.y, _get_weight(amount)) * (FALL_SIZE if flock.falls else 1.0)
	for index: int in mini(count, LIMIT - _motes.size()):
		var mote := Mote.new()
		var way := Vector3.RIGHT.rotated(Vector3.UP, _random.randf() * TAU)
		mote.flock = flock
		mote.from = from[(index * 7) % from.size()] + way * _random.randf() * 0.1
		mote.at = mote.from
		if flock.falls:
			mote.lift = way * _random.randf_range(0.6, 1.7) + Vector3.UP * _random.randf_range(0.2, 1.2)
			mote.bend = way * _random.randf_range(0.2, 0.6) + Vector3.UP * 0.5
		else:
			# 背後のカメラから、主人公の肩ごしと両脇に見えるように回り込む
			mote.lift = way * 0.5 + Vector3.UP * _random.randf_range(0.6, 1.5)
			mote.bend = way * _random.randf_range(0.6, 1.2) + Vector3.UP * _random.randf_range(0.1, 1.0)
		# 粒が少なくても、間をあけて続くようにする
		mote.wait = lerpf(times.x, times.y, (index + _random.randf()) / count)
		mote.seconds = _random.randf_range(times.z, times.w)
		mote.size = size * _random.randf_range(0.6, 1.25)
		_motes.append(mote)
	set_process(not _motes.is_empty())


## 体の骨の位置。体全体から抜けるように見せる。
func _get_body_points(actor: ActorBase) -> PackedVector3Array:
	var points := PackedVector3Array()
	var anim := actor.get_anim()
	var skeleton := anim.get_skeleton() if anim != null else null
	if skeleton == null:
		return PackedVector3Array([actor.get_lock_point()])
	for bone: int in skeleton.get_bone_count():
		points.append(skeleton.global_transform * skeleton.get_bone_global_pose(bone).origin)
	return points


func _process(delta: float) -> void:
	if delta <= 0.0:
		return
	if not _motes.is_empty():
		global_position = _motes[0].flock.goal  # 透ける物の重なりの順は、ここまでの距離で決まる
	var left: Array[Mote] = []
	var shown := 0
	for mote: Mote in _motes:
		mote.age += delta
		var done := clampf((mote.age - mote.wait) / mote.seconds, 0.0, 1.0)
		if done >= 1.0:
			_arrive(mote.flock)
			continue
		left.append(mote)
		if done <= 0.0:
			continue
		var was := mote.at
		mote.at = _get_point(mote, done)
		# 出る時にふくらみ、着く時は小鐘の大きさへ縮む
		var size := mote.size * smoothstep(0.0, 0.18, done) * (1.0 - 0.55 * done * done * done)
		_draw_mote(shown, mote.at, (mote.at - was) / delta, size, 0.55 * done if not mote.flock.falls else 0.8 * done)
		shown += 1
	_motes = left
	multimesh.visible_instance_count = shown
	visible = shown > 0
	if _motes.is_empty():
		_rest()


func _get_point(mote: Mote, done: float) -> Vector3:
	var flock := mote.flock
	if is_instance_valid(flock.player):
		flock.goal = get_chest(flock.player)
	var along := 1.0 - pow(1.0 - done, 1.5) if flock.falls else lerpf(done, done * done, 0.8)
	return mote.from.bezier_interpolate(mote.from + mote.lift, flock.goal + mote.bend, flock.goal, along)


## 初めの粒が着いた時に、胸の小鐘が 1 回だけ光る。
func _arrive(flock: Flock) -> void:
	if flock.feel == &"":
		return
	Fx.feel.play_on_player(flock.feel, flock.strength)
	flock.feel = &""


## burst_draw.gdshader の約束: 速さの向きへ伸び、COLOR.r が進むほど薄く青くなる。
func _draw_mote(index: int, at: Vector3, pace: Vector3, size: float, worn: float) -> void:
	multimesh.set_instance_transform(index, Transform3D(Basis.from_scale(Vector3.ONE * size), at - global_position))
	multimesh.set_instance_custom_data(index, Color(pace.x, pace.y, pace.z, 0.0))
	multimesh.set_instance_color(index, Color(worn, 0.0, 0.0, 1.0))


func _rest() -> void:
	multimesh.visible_instance_count = 0
	hide()
	set_process(false)
