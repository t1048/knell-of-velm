class_name IzelSalt
extends Node
## イゼルの塩の技 3 つ: 走る塩柱・塩の輪・浮く塩片。イゼルの子。当たり・時刻・届く形はここと SaltSpikes・SaltShard で決まる。
## 値は data/bosses.json の special。塩の輪だけは、共用の RingWave が当たりも受け持つ。
# STUB: BOS-3b … 見た目は仮。差し替える所: 床の合図 _make_warning、輪の姿 _send_ring の RingWave の色、
# 塩柱 SaltSpikes の「見た目」の節、塩片 SaltShard の _make_look と _on_break。

const SPIKES := &"salt_spikes"
const RING := &"salt_ring"
const SHARDS := &"salt_shards"
const SPIKES_AHEAD := 0.9  ## 塩柱の列が始まる所。体の中心から前へ m（刃を突いた所）
const RING_HEIGHT := 1.2
const RING_WIDTH := 0.6
const AIM_ANGLE := 60.0  ## 塩片が相手を狙える、正面からの片側の度
const WARNING_LIFT := 0.04

var _izel: BossBase
var _blades: IzelBlades
var _volley: HitData  ## 飛ばしている塩片の雛形。null なら飛ばしていない
var _volley_start: float = 0.0
var _volley_range: float = 0.0
var _sent: int = 0
var _warning: Node3D


func setup(izel: BossBase, blades: IzelBlades) -> void:
	_izel = izel
	_blades = blades
	izel.get_combat().fired.connect(_on_fired)


## 刻みごと。time は技の経過秒。命中の停止の間は呼ばれないので、塩片も体と一緒に止まる。
func follow(time: float) -> void:
	if _volley == null:
		return
	var special := _izel.get_boss_data().special
	while _volley != null and time >= _volley_start + _sent * special[&"shard_interval"] - 0.0001:
		_throw_shard(_sent)
		_sent += 1
		if _sent >= int(special[&"shard_count"]):
			_volley = null


## 技が終わったか、止められた。まだ飛ばしていない塩片と、床の合図をやめる。飛んでいる物は残る。
func stop() -> void:
	_volley = null
	glow_floor(false)


func _on_fired(move: MoveData, index: int, hit: HitData) -> void:
	match move.id:
		SPIKES:
			_send_spikes(move, hit)
		RING:
			_send_ring(move, index, hit)
		SHARDS:
			_volley = hit
			_volley_start = move.active[index].x
			_volley_range = move.range.y
			_sent = 0


## 区域に置く。段階の変わり目と撃破で消える。
func _add(thing: Node3D) -> void:
	thing.add_to_group(BossBase.SHOT_GROUP)
	_izel.get_parent().add_child(thing)


# --- 走る塩柱 ---

func _send_spikes(move: MoveData, hit: HitData) -> void:
	var special := _izel.get_boss_data().special
	var spikes := SaltSpikes.new()
	_add(spikes)
	spikes.start(hit, _izel.global_position + _izel.get_facing() * SPIKES_AHEAD, _izel.get_facing(),
			move.range.y - SPIKES_AHEAD, special[&"spike_speed"], special[&"spike_width"],
			int(special[&"spike_rows"]), special[&"spike_angle"])


# --- 塩の輪 ---

## 判定の始まりに中心から出て、終わりに range の端へ着く。
func _send_ring(move: MoveData, index: int, hit: HitData) -> void:
	var ring := RingWave.new()  # 色は、防げない敵の輪なので自動で赤橙
	_add(ring)
	ring.global_position = _izel.global_position
	var span := move.active[index]
	ring.start(hit, move.range.y, move.range.y / (span.y - span.x), RING_HEIGHT, RING_WIDTH)


## 輪の届く床が、危険の色になる。
func glow_floor(on: bool) -> void:
	if is_instance_valid(_warning):
		_warning.queue_free()
	_warning = null
	if on:
		_warning = _make_warning(DataDB.get_move(_izel.actor_id, RING).range.y)
		_add(_warning)
		_warning.global_position = _izel.global_position + Vector3.UP * WARNING_LIFT


## STUB: BOS-3b … 平らな円と、届く端の線だけ。
func _make_warning(radius: float) -> Node3D:
	var root := Node3D.new()
	root.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var disc := CylinderMesh.new()
	disc.top_radius = radius
	disc.bottom_radius = radius
	disc.height = 0.01
	var edge := TorusMesh.new()
	edge.inner_radius = radius - 0.08
	edge.outer_radius = radius
	edge.rings = 64
	edge.ring_segments = 4
	for part: Array in [[disc, 0.16], [edge, 0.9]]:
		var material := StandardMaterial3D.new()
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		material.albedo_color = Color(RingWave.DANGER, part[1])
		var shown := MeshInstance3D.new()
		shown.mesh = part[0]
		shown.material_override = material
		shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(shown)
	return root


# --- 浮く塩片 ---

## 右・左・右・左・右の刃の先から、その瞬間に相手がいる所へまっすぐ飛ぶ。追わないので、横へ動き続ければ当たらない。
func _throw_shard(index: int) -> void:
	var special := _izel.get_boss_data().special
	var from := _blades.get_point(index % 2)
	var way := _izel.get_facing()
	var target := _izel.get_target()
	if target != null:
		var aim := target.get_lock_point() - from
		if rad_to_deg(way.angle_to(Vector3(aim.x, 0.0, aim.z))) <= AIM_ANGLE:
			way = aim.normalized()
	var shard := SaltShard.new()
	_add(shard)
	shard.lifetime = _volley_range / special[&"shard_speed"]
	shard.launch(_volley.copy(), from, way * special[&"shard_speed"], 0.0, null)
