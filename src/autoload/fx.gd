extends Node
## 粒子などの効果のプール（architecture.md 5.11）。毎回作って捨てず、使い回す。
## 命中などの出来事に合わせて出すのは、子の FeelDirector（src/fx/feel_director.gd）。
## 効果を足すとき: src/fx/effects/<ID>.tscn（根は FxEffect）を作り、IDS に足す。
## 粒でない物: 響撃の波は RingWave、残響の粒は EchoMotes、火だまりは当たる物（src/enemies/lantern_bearer/fire_pool.gd）。
# 無い効果は debug ビルドで 1 回だけ警告する。

const PATH := "res://src/fx/effects/%s.tscn"
const IDS: Array[StringName] = [
	&"spark", &"splash", &"salt_burst", &"dust", &"parry_ring", &"shield_mark", &"warn",
	&"ripple", &"wade", &"ember", &"douse", &"rubble", &"salt_spray", &"salt_fall",
	&"heal", &"refill", &"bell_glow",
]
const WARN := &"warn"
const LEVEL_WARM := preload("res://src/world/level_warm.gd")
const LOOK_WARM := preload("res://src/fx/look_warm.gd")
const WARM_FRAMES := 4  ## 暗転の間に、全部の描き方を 1 度使っておくフレームの数。初めて出る瞬間に、描き方の用意で止まらない
const WARM_AHEAD := 1.0  ## そのとき置く所。カメラの前 m
const WARM_SIZE := 0.01
## 火の材質と形。起動のときに本体のスレッドで読んでおく。区域と一緒に裏で初めて読むと、終了時に漏れの知らせが出る。
const FIRE: Array[Resource] = [
	preload("res://assets/fx/flame.gdshader"), preload("res://assets/fx/fire_floor.gdshader"),
	preload("res://assets/fx/fire_ball.gdshader"),
]

var fire_lights := FireLights.new()  ## 同時に灯る火の光を絞る
var feel := FeelDirector.new()  ## 手応え。主人公に出す物は play_on_player
var echoes := EchoMotes.new()  ## 残響の粒

var _pools: Dictionary[StringName, Array] = {}  ## ID → FxEffect の並び
var _warned: Dictionary[StringName, bool] = {}
var _warm_left: int = WARM_FRAMES
var _samples: Node3D  ## 暗転の間だけ置く見本
var _shaders: Array[Shader] = []  ## 区域とボスのシェーダー。持ち続ける
var _kept: Dictionary[String, BaseMaterial3D] = {}  ## keep_look で持っている描き方


func _ready() -> void:
	for id: StringName in IDS:
		var scene := load(PATH % id) as PackedScene
		var pool: Array[FxEffect] = []
		if scene != null:
			var first := scene.instantiate() as FxEffect
			pool.append(first)
			for index: int in range(1, first.pool_size):
				pool.append(scene.instantiate() as FxEffect)
		for effect: FxEffect in pool:
			add_child(effect)
		_pools[id] = pool
	add_child(feel)
	add_child(echoes)
	add_child(WaterFeet.new())
	add_child(fire_lights)
	set_process(false)
	Events.player_spawned.connect(_on_player_spawned)


func spawn(id: StringName, position: Vector3, direction: Vector3 = Vector3.UP) -> void:
	spawn_sized(id, position, direction, 1.0)


## 大きさつき。1 が基準。
func spawn_sized(id: StringName, position: Vector3, direction: Vector3, size: float) -> void:
	var effect := _take(id)
	if effect != null:
		effect.play(position, direction, size)


## to についていき、seconds 秒出し続ける。to が消えるか倒れたら止まる。
func attach(id: StringName, to: Node3D, seconds: float) -> void:
	var effect := _take(id)
	if effect != null:
		effect.play(to.global_position, Vector3.UP, 1.0, to, seconds)


## to から lift だけ離れた所に 1 度だけ出し、to についていく。
func attach_sized(id: StringName, to: Node3D, lift: Vector3, size: float) -> void:
	var effect := _take(id)
	if effect != null:
		effect.play(to.get_global_transform_interpolated().origin + lift, Vector3.UP, size, to)


## 防げない攻撃の赤橙の光と、合図の音。seconds は予備動作の長さ。
## 音も必ず一緒に出す。敵の側でも鳴らしていれば、同じ瞬間なので 1 回にまとまる（audio.md 6.5）。
func warn_flash(actor: ActorBase, seconds: float) -> void:
	AudioManager.play_sfx_at(&"cue_unguardable", actor.get_lock_point())
	var effect := _take(WARN)
	if effect != null:
		effect.play(actor.get_lock_point(), Vector3.UP, 1.0, actor, maxf(seconds - effect.seconds, 0.0))


## to についている効果を消す（技を中断された敵の、赤橙の光など）。
func detach(to: Node3D) -> void:
	for id: StringName in _pools:
		for effect: FxEffect in _pools[id]:
			if effect.is_following(to):
				effect.stop()


## actor の Hitboxes の下の、刃の形（カプセル）の判定すべてに軌跡を付ける。付いていれば何もしない。
func add_trails(actor: ActorBase) -> void:
	for node: Node in actor.get_node(^"Hitboxes").get_children():
		if node is Hitbox and WeaponTrail.find_on(node as Hitbox) == null:
			node.add_child(WeaponTrail.new())


## コードで作った材質（写して光らせた物など）の描き方を、捨てられないようにする。使う体がいなくなるとシェーダーごと消え、
## 次に置いた時にまた作る。その控えは本体のスレッドがディスクから読むので、混んでいると 1 コマが 100 ms を超えて止まる。
## 画像は持たない。id ごとに 1 つだけ持つ。
func keep_look(id: String, look: BaseMaterial3D) -> void:
	if _kept.has(id):
		return
	var copy := look.duplicate() as BaseMaterial3D
	for slot: int in BaseMaterial3D.TEXTURE_MAX:
		copy.set_texture(slot as BaseMaterial3D.TextureParam, null)
	copy.get_rid()  # 誰にも使われていない材質は、呼ぶまでシェーダーを作らない
	_kept[id] = copy


## 空いている物。無ければ、いちばん古い物を使い直す。
func _take(id: StringName) -> FxEffect:
	var oldest: FxEffect = null
	for effect: FxEffect in _pools.get(id, []):
		if not effect.is_playing():
			return effect
		if oldest == null or effect.get_age() > oldest.get_age():
			oldest = effect
	if oldest == null:
		_warn_missing(id)
	return oldest


func _warn_missing(id: StringName) -> void:
	if OS.is_debug_build() and not _warned.has(id):
		_warned[id] = true
		push_warning("Fx: 無い効果: " + id)


# --- 描き方の用意 ---

## 暗転の間の描き方の用意が終わっていない。
func is_warming() -> bool:
	return is_processing() and _warm_left > 0


## 初めて区域に立つ時は、画面が暗い。その間だけ行う。
func _on_player_spawned(_player: Player) -> void:
	set_process(_warm_left > 0 and Game.get_mode() == Game.Mode.LOADING)


func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var at := camera.global_position - camera.global_basis.z * WARM_AHEAD
	if _warm_left == WARM_FRAMES:
		_warm_wave(at)
		_warm_samples(at)
	for id: StringName in _pools:
		if not _pools[id].is_empty():
			var effect := _pools[id][0] as FxEffect
			if _warm_left == WARM_FRAMES:
				effect.play(at, Vector3.UP, WARM_SIZE)
			effect.global_position = at
			if _warm_left == 1:
				effect.stop()
	echoes.warm(at)
	_warm_left -= 1
	if _warm_left <= 0:
		echoes.clear()
		if is_instance_valid(_samples):
			_samples.hide()
			_samples.queue_free()
			_samples = null
		set_process(false)


## 灯持ちの火の玉と火だまり（プールを持たず、出るたびに作る物）と、区域とボスのシェーダー。
func _warm_samples(at: Vector3) -> void:
	_samples = Node3D.new()
	add_child(_samples)
	_samples.global_position = at
	_samples.scale = Vector3.ONE * WARM_SIZE
	_samples.add_child(FireShell.make_look())
	_samples.add_child(FirePool.make_sample())
	_samples.add_child(LEVEL_WARM.make_samples(_shaders))
	if Game.get_player() != null:
		_samples.add_child(LOOK_WARM.make_samples(Game.get_player()))


func _warm_wave(at: Vector3) -> void:
	var ring := RingWave.new()
	ring.flash = 0.0
	ring.glow = 0.01
	add_child(ring)
	ring.global_position = at
	ring.start(null, 0.1, 1.0, 0.01, 0.05)
