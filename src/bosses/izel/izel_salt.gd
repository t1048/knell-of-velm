class_name IzelSalt
extends Node
## イゼルの塩の技 3 つ: 走る塩柱・塩の輪・浮く塩片。イゼルの子。いつ何を出すかと、出した物の片付けを受け持つ。
## 値は data/bosses.json の special。当たりと見た目は SaltSpikes・SaltShard、輪は共用の RingWave と、床の色の SaltFloor。

const SPIKES := &"salt_spikes"
const RING := &"salt_ring"
const SHARDS := &"salt_shards"
const SPIKES_AHEAD := 0.9  ## 塩柱の列が始まる所。体の中心から前へ m（刃を突いた所）
const CRACK_SHARE := 0.8  ## ひびは、刃を突いてから塩柱が出るまでの、この割合で端まで走る
const RING_HEIGHT := 1.2
const RING_WIDTH := 0.6
const RING_GLOW := 1.7
const RING_CHIPS := 110  ## 輪が通った床から跳ねる塩
const AIM_ANGLE := 60.0  ## 塩片が相手を狙える、正面からの片側の度
const FLOAT_EVERY := 0.07  ## 塩片が 1 つずつ浮き上がる間隔 秒
const TIP_OVER := Vector2(0.24, 0.05)  ## 立って浮いている塩片が、放つ何秒前から倒れ始め、何秒前に相手を指し終えるか
## 塩片の並ぶ所。x = 0 右・1 左の刃の先・0.5 その真ん中、y = 外へ m、z = 上へ m。放つ順
const PLACES: Array[Vector3] = [
	Vector3(0.0, 0.0, 0.0), Vector3(1.0, 0.0, 0.0), Vector3(0.0, 0.6, -0.25), Vector3(1.0, 0.6, -0.25), Vector3(0.5, 0.0, 0.35),
]

var _izel: BossBase
var _blades: IzelBlades
var _spikes: SaltSpikes  ## ひびだけが走っていて、まだ出ていない塩柱
var _floor: SaltFloor
var _held: Array[SaltShard] = []  ## 浮いている塩片。放った所と砕けた所は null
var _floated: float = -1.0  ## 浮かせ始めた技の秒。負なら浮かせていない
var _volley: HitData  ## 飛ばしている塩片の雛形。null なら飛ばしていない
var _volley_start: float = 0.0  ## 1 つ目を放つ技の秒
var _volley_range: float = 0.0
var _sent: int = 0


func setup(izel: BossBase, blades: IzelBlades) -> void:
	_izel = izel
	_blades = blades
	izel.get_combat().fired.connect(_on_fired)
	izel.add_child(SaltWarmUp.new())


## 刻みごと。time は技の経過秒。命中の停止の間は呼ばれないので、塩片と床の色も体と一緒に止まる。
func follow(time: float) -> void:
	if is_instance_valid(_floor):
		_floor.set_fill(time / DataDB.get_move(_izel.actor_id, RING).active[0].x)
	if _floated >= 0.0:
		_float_shards(time)
	var special := _izel.get_boss_data().special
	while _volley != null and time >= _volley_start + _sent * special[&"shard_interval"] - 0.0001:
		_throw_shard(_sent)
		_sent += 1
		if _sent >= int(special[&"shard_count"]):
			_volley = null
			_floated = -1.0
			_held.clear()


## 技が終わったか、止められた。まだ出していない物と、床の色をやめる。出た物（走る塩柱・輪・飛ぶ塩片）は残る。
func stop() -> void:
	_volley = null
	_floated = -1.0
	for shard: SaltShard in _held:
		if is_instance_valid(shard):
			shard.crumble()
	_held.clear()
	if is_instance_valid(_spikes):
		_spikes.cancel()
	_spikes = null
	glow_floor(false)


func _on_fired(move: MoveData, index: int, hit: HitData) -> void:
	match move.id:
		SPIKES:
			if not is_instance_valid(_spikes):
				crack_floor()
			_spikes.launch(hit, _izel.get_boss_data().special[&"spike_speed"])
			_spikes = null
			WorldPart.shake(&"izel_spikes")
		RING:
			_send_ring(move, index, hit)
		SHARDS:
			_volley = hit
			_volley_range = move.range.y
			_sent = 0


## 区域に置く。段階の変わり目と撃破で消える。
func _add(thing: Node3D) -> void:
	thing.add_to_group(BossBase.SHOT_GROUP)
	_izel.get_parent().add_child(thing)


# --- 走る塩柱 ---

## 刃を床に突いた。3 列の道筋が決まり、ひびが走る。ここから先、イゼルは向きを変えない（データの track_until）。
func crack_floor() -> void:
	var move := DataDB.get_move(_izel.actor_id, SPIKES)
	var special := _izel.get_boss_data().special
	_spikes = SaltSpikes.new()
	_add(_spikes)
	_spikes.lay(_izel.global_position + _izel.get_facing() * SPIKES_AHEAD, _izel.get_facing(),
			move.range.y - SPIKES_AHEAD, special[&"spike_width"], int(special[&"spike_rows"]), special[&"spike_angle"],
			(move.active[0].x - _izel.get_anim().get_time()) * CRACK_SHARE)


# --- 塩の輪 ---

## 判定の始まりに中心から出て、終わりに range の端へ着く。
func _send_ring(move: MoveData, index: int, hit: HitData) -> void:
	var span := move.active[index]
	var reach := move.range.y
	var speed := reach / (span.y - span.x)
	var ring := RingWave.new()  # 色は、防げない敵の輪なので自動で赤橙
	ring.glow = RING_GLOW
	_add(ring)
	ring.global_position = _izel.global_position
	ring.start(hit, reach, speed, RING_HEIGHT, RING_WIDTH)
	if is_instance_valid(_floor):
		_floor.sweep(speed)
	var chips := SaltChips.new()
	for count: int in RING_CHIPS:
		var way := Vector3.FORWARD.rotated(Vector3.UP, randf() * TAU)
		var far := sqrt(randf_range(0.02, 1.0)) * reach
		chips.add(way * far, way, far / speed, randf_range(0.4, 0.8), randf_range(0.02, 0.07))
	_add(chips)
	chips.global_position = _izel.global_position
	chips.play(Vector2(1.0, 3.6), 2.2, 0.8)
	WorldPart.shake(&"izel_ring")


## 輪の届く床の塩が、危険の色になる。
func glow_floor(on: bool) -> void:
	if is_instance_valid(_floor):
		_floor.fade_out()
	_floor = null
	if on:
		_floor = SaltFloor.new()
		_add(_floor)
		_floor.global_position = _izel.global_position
		_floor.start(DataDB.get_move(_izel.actor_id, RING).range.y, RingWave.DANGER)


# --- 浮く塩片 ---

## 手を上げ始めた。1 つずつ浮き上がり、刃の先のまわりに立って並ぶ。放つ直前に、順に倒れて相手を指す。
func float_shards() -> void:
	_held.clear()
	_floated = _izel.get_anim().get_time()
	_volley_start = DataDB.get_move(_izel.actor_id, SHARDS).active[0].x


func _float_shards(time: float) -> void:
	var count := int(_izel.get_boss_data().special[&"shard_count"])
	while _held.size() < count and time >= _floated + _held.size() * FLOAT_EVERY:
		var shard := SaltShard.new()
		_add(shard)
		_held.append(shard)
		_place_shard(_held.size() - 1, time)
		shard.reset_physics_interpolation()
	for index: int in _held.size():
		_place_shard(index, time)


func _place_shard(index: int, time: float) -> void:
	if not _is_held(index):
		return
	var place := PLACES[index % PLACES.size()]
	var right := _izel.get_facing().cross(Vector3.UP)
	var out := right * place.y * (1.0 if place.x < 0.5 else -1.0)
	var bob := Vector3.UP * (place.z + 0.05 * sin(time * 5.0 + index * 1.7))
	var at := _blades.get_point(0).lerp(_blades.get_point(1), place.x) + out + bob
	var release := _volley_start + index * _izel.get_boss_data().special[&"shard_interval"]
	var tipped := smoothstep(release - TIP_OVER.x, release - TIP_OVER.y, time)
	_held[index].hover(at, Vector3.UP.slerp(_aim(at), tipped).normalized(), right)


func _is_held(index: int) -> bool:
	return index < _held.size() and is_instance_valid(_held[index]) and not _held[index].is_broken()


## 右・左・右・左・真ん中の順に、その瞬間に相手がいる所へまっすぐ飛ぶ。追わないので、横へ動き続ければ当たらない。
func _throw_shard(index: int) -> void:
	if not _is_held(index):
		return  # 浮いている間に、響きで砕かれた
	var speed: float = _izel.get_boss_data().special[&"shard_speed"]
	var shard := _held[index]
	_held[index] = null
	shard.lifetime = _volley_range / speed
	shard.launch(_volley.copy(), shard.global_position, _aim(shard.global_position) * speed, 0.0, null)


## at から相手への向き。正面から外れすぎた相手は狙えず、まっすぐ前になる。
func _aim(at: Vector3) -> Vector3:
	var way := _izel.get_facing()
	var target := _izel.get_target()
	if target != null:
		var aim := target.get_lock_point() - at
		if rad_to_deg(way.angle_to(Vector3(aim.x, 0.0, aim.z))) <= AIM_ANGLE:
			return aim.normalized()
	return way
