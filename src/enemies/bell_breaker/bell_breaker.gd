class_name BellBreaker
extends EnemyBase
## 鐘割り（combat.md 13 章）。固有なのは、踏み鳴らしと背の鐘の輪、割れ目の赤橙の光、重い体の粉と揺れ。
## 技の選び方は BreakerBrain、攻撃の間ひるまないのは breaker_attack.gd。輪の値は data/enemies.json の special。

const BELL := &"Bell"
const MAUL := &"WeaponR"
const MAUL_HEAD := Vector3(0.0, 1.1, 0.0)  ## 骨 MAUL から見た、槌の頭の真ん中 m
const KNEES: Dictionary[String, StringName] = {"L": &"LeftLowerLeg", "R": &"RightLowerLeg"}
const FEET: Dictionary[String, StringName] = {"L": &"LeftFoot", "R": &"RightFoot"}
const STOMP_FOOT := Vector3(-0.31, 0.0, -0.36)  ## 踏み鳴らす左足。体の足元から m（characters-notes.md 16 章）
const STONE := Color("#9db0b3")  ## 踏み鳴らしの輪。防げるので暖色にせず、響撃の青とも分ける石の粉の色
const KNELL := &"breaker_toll"
const KNELL_RING := Vector2(3.0, 3.5)  ## 倒れて鐘が鳴ったときの、当たらない輪。x = 半径 m、y = 速さ m/秒
const LIGHT_ENERGY := 1.8
const LIGHT_RANGE := 6.0
const QUAKE_RANGE := 11.0  ## 主人公がこれより遠ければ、揺れも振動も無い m
const PROBE_UP := 0.6  ## 床を探し始める高さ m
const FLOOR_LIFT := 0.06
const WALL_MASK := 1
const CALM := 0.8  ## 崩れと致命から立ち直って、次に攻めるまでの最短 秒

var _light: FireLight  ## 割れ目から床へこぼれる光

@onready var _glow := $Glow as BossGlow


func _ready() -> void:
	super()
	get_combat().fired.connect(_on_fired)
	_glow.setup(get_anim())
	var holder := BoneAttachment3D.new()
	holder.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	get_anim().get_skeleton().add_child(holder)
	holder.bone_name = BELL
	_light = FireLight.new()
	_light.light_color = BossGlow.HOT
	_light.omni_range = LIGHT_RANGE
	holder.add_child(_light)
	set_process(false)


## 休息・復帰。遠ければすぐ処理が止まるので、割れ目の光は待たずに消す。
func reset_to_spawn() -> void:
	super()
	_glow.reset()
	if _light != null:  # 始めの 1 回は、まだ見た目がそろっていない
		_light.strength = 0.0
		set_process(false)


## 割れ目の光が変わっている間だけ動く。
func _process(_delta: float) -> void:
	_light.strength = LIGHT_ENERGY * _glow.get_level()
	if not _glow.is_processing():
		set_process(false)


func _set_glow(lit: bool) -> void:
	_glow.set_lit(lit)
	set_process(true)


## 判定が一瞬の 2 つの技だけがここへ来る。
func _on_fired(move: MoveData, _index: int, hit: HitData) -> void:
	if move.id == BreakerBrain.STOMP:
		var ring := RingWave.new()
		ring.tint = STONE
		ring.glow = 0.8
		ring.flash = 0.0
		_send(ring, hit, _find_foot(), "stomp")
	elif move.id == BreakerBrain.TOLL:
		var ring := RingWave.new()  # 色は、防げない敵の輪なので自動で赤橙
		ring.glow = 2.2
		_send(ring, hit, global_position, "toll")


func _send(ring: RingWave, hit: HitData, at: Vector3, kind: String) -> void:
	var special := get_enemy_data().special
	get_parent().add_child(ring)
	ring.global_position = at
	ring.start(hit, special[StringName(kind + "_radius")], special[StringName(kind + "_speed")],
			special[StringName(kind + "_height")], special[StringName(kind + "_width")])


## 踏み鳴らす足の所。壁に食い込むなら体の足元（輪が壁の向こうへ出ない）。
func _find_foot() -> Vector3:
	var foot := global_transform * STOMP_FOOT
	var up := Vector3.UP * PROBE_UP
	var wall := get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(global_position + up, foot + up, WALL_MASK))
	return foot if wall.is_empty() else global_position


func _on_action_event(event_name: StringName, value: String) -> void:
	super(event_name, value)
	match event_name:
		&"glow":
			_set_glow(value == "on")
		&"foot":
			_quake(&"breaker_step", _get_bone_point(FEET.get(value, FEET["R"])))
		&"strike":
			match value:
				"maul":
					_quake(&"breaker_slam", _get_bone_point(MAUL, MAUL_HEAD))
				"foot":
					_quake(&"breaker_stomp", _find_foot())
				"bell":
					_quake(&"breaker_toll", global_position)
		&"pull", &"brace":
			_quake(&"breaker_step", _get_bone_point(MAUL, MAUL_HEAD))
		&"knee":
			_quake(&"breaker_stomp", _get_bone_point(KNEES.get(value, KNEES["R"])))
		&"toll":
			_ring_knell()


## 倒れた背の鐘が 1 回だけ鳴る。輪は見た目だけで、誰にも当たらない。
func _ring_knell() -> void:
	var at := _get_bone_point(BELL)
	_quake(&"breaker_slam", at)
	AudioManager.play_sfx_at(KNELL, at)
	var ring := RingWave.new()
	ring.tint = STONE
	ring.glow = 0.6
	ring.flash = 0.0
	get_parent().add_child(ring)
	ring.global_position = Vector3(at.x, global_position.y, at.z)
	ring.start(null, KNELL_RING.x, KNELL_RING.y, 0.3, 0.5)


## 床の粉と、近いほど強い揺れ。水の床では粉の代わりに飛沫。床が無ければ（縁の外）粉は出ない。
func _quake(kind: StringName, at: Vector3) -> void:
	var feel := DataDB.get_feel(kind)
	var from := Vector3(at.x, maxf(at.y, global_position.y) + PROBE_UP, at.z)
	var ground := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(
			from, Vector3(at.x, global_position.y - PROBE_UP, at.z), EnemyMotor.FLOOR_MASK, [get_rid()]))
	if not ground.is_empty():
		var spot: Vector3 = ground["position"]
		var wet := WaterFeet.get_water_height(ground["collider"] as Object, spot.y) > spot.y
		for effect: StringName in feel.effects:
			Fx.spawn_sized(&"splash" if wet else effect, spot + Vector3.UP * FLOOR_LIFT, Vector3.UP, feel.size)
	var player := Game.get_player()
	var camera := Game.get_camera()
	if player == null or camera == null:
		return
	var share := 1.0 - clampf(player.global_position.distance_to(global_position) / QUAKE_RANGE, 0.0, 1.0)
	if share > 0.0:
		camera.shake(feel.shake.x * share, feel.shake.y)
		InputDevice.vibrate(feel.rumble.x * share, feel.rumble.y * share, feel.rumble_time)


func _get_bone_point(bone: StringName, offset: Vector3 = Vector3.ZERO) -> Vector3:
	var skeleton := get_anim().get_skeleton()
	return skeleton.global_transform * (skeleton.get_bone_global_pose(skeleton.find_bone(bone)) * offset)


## 技がどう終わっても（崩れ・死亡）、割れ目の光を残さない。
func _on_transitioned(from: StringName, to: StringName) -> void:
	super(from, to)
	if from == ATTACK and to != ATTACK:
		_set_glow(false)
	if from in [STAGGER, CRITICAL] and to == CHASE:
		get_brain().delay_attack(CALM)


## 軽攻撃ではひるまず hit_light に入らないため、攻撃中・崩れ・死亡以外の被弾で鳴らす。
func _on_hit_received(hit: HitData, result: HitResult) -> void:
	var attacking := get_state() == ATTACK
	super(hit, result)
	if result.outcome == Defs.Outcome.HIT and not result.just_broken and not attacking:
		speak("hurt")


func take_critical(attacker: ActorBase, kind: Defs.CriticalKind, damage: float) -> void:
	super(attacker, kind, damage)
	speak("hurt")
