class_name SaltLancer
extends EnemyBase
## 塩の槍兵（combat.md 13 章）。固有なのは、関節の目地の青い光、突進で走る足の粉、壁を突いた塩の飛沫、倒れて崩れる塩。
## 技の選び方は LancerBrain、下がり方は LancerFooting、突進の止まり方は lancer_attack.gd。

const FEET: Dictionary[String, StringName] = {"L": &"LeftFoot", "R": &"RightFoot"}
const STEP := &"lancer_step"  ## data/feel.json の行
const STRIKE := &"lancer_strike"
const WALL_SOUND := &"wall_dull"
const FELT_RANGE := 9.0  ## 主人公がこれより遠ければ、揺れも振動も無い m
const FLOOR_LIFT := 0.06
const PROBE_UP := 0.6  ## 床を探し始める高さ m
const SEAM_CALM := 0.4  ## 光をふだんの強さへ戻す秒
const CONTACTS: Array[Defs.Outcome] = [
	Defs.Outcome.HIT, Defs.Outcome.BLOCKED, Defs.Outcome.GUARD_BROKEN, Defs.Outcome.KILLED]
const CALM_STATES: Array[StringName] = [IDLE, PATROL, CHASE, CIRCLE, RECOVER, SEARCH, RETURN]
## 倒れてから塩が崩れる時刻 秒、落ちる所の骨、手応えの行。右膝・左膝が着き、動かなくなってから肩と頭が崩れる。
const CRUMBLE: Array[Array] = [
	[0.50, &"RightLowerLeg", &"lancer_knee"], [0.70, &"LeftLowerLeg", &"lancer_knee"],
	[1.80, &"RightUpperArm", &"lancer_crumble"], [2.10, &"Head", &"lancer_crumble"],
	[2.45, &"LeftUpperArm", &"lancer_crumble"],
]

var _footing := LancerFooting.new()
var _contact: bool = false  ## 今の突進が、相手か盾に当たったか
var _dead: float = 0.0  ## 倒れてからの秒
var _crumbled: int = 0  ## CRUMBLE の、済んだ数

@onready var _seam := $Seam as LancerSeam


func _ready() -> void:
	_footing.setup(self)
	super()
	_seam.setup(get_anim())
	Events.hit_landed.connect(_on_hit_landed)


func _physics_process(delta: float) -> void:
	super(delta)
	if get_state() == DEATH and not is_frozen():
		_crumble(delta)


func reset_to_spawn() -> void:
	super()
	_footing.reset()
	_seam.reset()


func get_footing() -> LancerFooting:
	return _footing


# --- 突進（lancer_attack.gd が使う） ---

func clear_contact() -> void:
	_contact = false


func has_contact() -> bool:
	return _contact


## 突進を途中で止めた。明るくした目地を戻す（クリップの events は飛ばされる）。
func dim_seam() -> void:
	_seam.fade_to(1.0, SEAM_CALM)


## 穂先が壁か柱を突いた。
func strike_wall(at: Vector3, normal: Vector3) -> void:
	var feel := DataDB.get_feel(STRIKE)
	for effect: StringName in feel.effects:
		Fx.spawn_sized(effect, at, normal + Vector3.UP * 0.4, feel.size)
	AudioManager.play_sfx_at(WALL_SOUND, at)
	_shake(feel)


func _on_hit_landed(hit: HitData, result: HitResult) -> void:
	if is_instance_valid(hit.attacker) and hit.attacker == self and hit.move_id == LancerBrain.CHARGE \
			and CONTACTS.has(result.outcome):
		_contact = true


# --- 光と塩 ---

func _on_action_event(event_name: StringName, value: String) -> void:
	super(event_name, value)
	if event_name == &"seam":
		_seam.follow(value)
	elif event_name == &"foot" and get_state() == ATTACK and (get_brain() as LancerBrain).was_charge():
		_drop_on_floor(STEP, _get_bone_point(FEET.get(value, FEET["R"])))


## 突進・崩れ・致命がどう途切れても、動き出すときには、ふだんの光に戻っている。
func _on_transitioned(from: StringName, to: StringName) -> void:
	super(from, to)
	if to == DEATH:
		_dead = 0.0
		_crumbled = 0
	elif CALM_STATES.has(to) and _seam.get_goal() != 1.0:
		dim_seam()


func _crumble(delta: float) -> void:
	_dead += delta
	while _crumbled < CRUMBLE.size() and _dead >= CRUMBLE[_crumbled][0]:
		var part := CRUMBLE[_crumbled]
		_crumbled += 1
		if not get_motor().is_grounded():
			continue  # 穴へ落ちている
		if part[2] == &"lancer_knee":
			_drop_on_floor(part[2], _get_bone_point(part[1]))
		else:
			var feel := DataDB.get_feel(part[2])
			for effect: StringName in feel.effects:
				Fx.spawn_sized(effect, _get_bone_point(part[1]), Vector3.UP, feel.size)


## 足もとの粉。水の床では飛沫。床が無ければ（縁の外）出さない。
func _drop_on_floor(kind: StringName, at: Vector3) -> void:
	var feel := DataDB.get_feel(kind)
	var from := Vector3(at.x, global_position.y + PROBE_UP, at.z)
	var ground := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(
			from, from + Vector3.DOWN * PROBE_UP * 2.0, EnemyMotor.FLOOR_MASK, [get_rid()]))
	if ground.is_empty():
		return
	var spot: Vector3 = ground["position"]
	var wet := WaterFeet.get_water_height(ground["collider"] as Object, spot.y) > spot.y
	for effect: StringName in feel.effects:
		Fx.spawn_sized(&"splash" if wet else effect, spot + Vector3.UP * FLOOR_LIFT, Vector3.UP, feel.size)
	_shake(feel)


func _shake(feel: FeelData) -> void:
	var player := Game.get_player()
	var camera := Game.get_camera()
	if player == null or camera == null:
		return
	var share := 1.0 - clampf(player.global_position.distance_to(global_position) / FELT_RANGE, 0.0, 1.0)
	if share <= 0.0:
		return
	if feel.shake.x > 0.0:
		camera.shake(feel.shake.x * share, feel.shake.y)
	if feel.rumble_time > 0.0:
		InputDevice.vibrate(feel.rumble.x * share, feel.rumble.y * share, feel.rumble_time)


func _get_bone_point(bone: StringName) -> Vector3:
	var skeleton := get_anim().get_skeleton()
	return skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone(bone)).origin
