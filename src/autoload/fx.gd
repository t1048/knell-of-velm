extends Node
## 粒子などの効果のプール（architecture.md 5.11）。毎回作って捨てず、使い回す。
## 命中などの出来事に合わせて出すのは、子の FeelDirector（src/fx/feel_director.gd）。
## 効果を足すとき: src/fx/effects/<ID>.tscn（根は FxEffect）を作り、IDS に足す。
# STUB: FX-2 … shockwave・art_clear_aura・echo_rise・heal・bell_glow はまだ無い。火だまりは効果でなく、当たる物（src/enemies/lantern_bearer/fire_pool.gd）。
# 無い効果は debug ビルドで 1 回だけ警告する。

const PATH := "res://src/fx/effects/%s.tscn"
const IDS: Array[StringName] = [
	&"spark", &"splash", &"salt_burst", &"dust", &"parry_ring", &"shield_mark", &"warn",
	&"ripple", &"wade", &"ember", &"douse", &"rubble", &"salt_spray", &"salt_fall",
]
const WARN := &"warn"
## 火の材質と形。起動のときに本体のスレッドで読んでおく。区域と一緒に裏で初めて読むと、終了時に漏れの知らせが出る。
const FIRE: Array[Resource] = [
	preload("res://assets/fx/flame.gdshader"), preload("res://assets/fx/fire_floor.gdshader"),
	preload("res://assets/fx/fire_ball.gdshader"),
]

var fire_lights := FireLights.new()  ## 同時に灯る火の光を絞る

var _pools: Dictionary[StringName, Array] = {}  ## ID → FxEffect の並び
var _warned: Dictionary[StringName, bool] = {}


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
	add_child(FeelDirector.new())
	add_child(WaterFeet.new())
	add_child(fire_lights)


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
