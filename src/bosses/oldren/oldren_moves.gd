class_name OldrenMoves
extends BossBase
## 沈王オルドレン（combat.md 14 章）。固有なのは、離れた相手・下がる相手への技の選び方、重い体が床に着く粉と揺れ、
## 段階の変わり目（布がほどける・楔が落ちる・胸と大鐘が光る）、2 段階目の輪（OldrenToll）。登場で主人公の小鐘が鳴るのはイゼルと同じ。
## 技の時刻は data/moves/oldren.json、選び方・段階・演出は data/bosses.json。跳び込みの止まり方は states/boss_attack.gd。
## 大鐘は、区域に置いた GreatBell をグループで探す。無ければ、鐘の動きだけが無くなる。

const LEAP := &"king_leap"
const OVERHEAD := &"king_overhead"
const RINGING := &"oldren_toll"  ## 変わり目の 5.0 秒の、大鐘の音
const FIRST_TOLL := Vector2(0.6, 4.0)  ## 変わり目で、揺れ始めてから鳴るまでの秒と、その振れ幅 度
const SWORD := &"WeaponR"
const TIP := Vector3(0.0, 1.72, 0.0)  ## 剣先。骨 SWORD から m
const HILT := Vector3(0.0, -0.45, 0.0)  ## 柄頭
const FEET: Dictionary[String, StringName] = {"L": &"LeftFoot", "R": &"RightFoot"}
const KNEES: Dictionary[String, StringName] = {"L": &"LeftLowerLeg", "R": &"RightLowerLeg"}
const KNEEL_SPEED := 4.0  ## 変わり目に持ち込む速さの上限 m/s
const FLOOR_LIFT := 0.06
const QUAKE_RANGE := 14.0  ## 主人公がこれより遠ければ、揺れも振動も無い m
const NEAR := 2.0  ## 懐とみなす、相手までの m
const LIGHT_OUT := 0.8  ## 撃破で座り込んでから、胸の光が消えるまで 秒

var _bell: GreatBell
var _look := OldrenLook.new()
var _toll := OldrenToll.new()


func _ready() -> void:
	super()
	var warm_up := OldrenWarmUp.new()
	warm_up.head = get_anim().find_child(OldrenLook.BARE, true, false) as Node3D
	add_child(warm_up)


func setup(data: EnemyData, region: RegionData) -> void:
	_look.setup(get_anim())
	super(data, region)


func set_bounds(center: Vector3, radius: float) -> void:
	super(center, radius)
	_bell = null
	for node: Node in get_tree().get_nodes_in_group(GreatBell.GROUP):
		var bell := node as GreatBell
		if not bell.is_queued_for_deletion() and bell.get_floor_point().distance_to(center) < radius:
			_bell = bell
	_toll.setup(self, _bell, radius)


func _physics_process(delta: float) -> void:
	super(delta)
	if is_frozen():
		return
	if get_state() == ATTACK:
		_toll.follow(get_anim().get_time(), delta)
	_look.advance(delta, get_boss_data().special[&"toll_beat"], _lit)


# --- 始まりと終わり ---

## 布・胸の光・楔・大鐘を、始めの姿へ戻す。
func reset_to_spawn() -> void:
	super()
	_toll.stop()
	_look.put(false, false)
	if _bell != null:
		_bell.reset()


## 倒した後の姿。布は無く、胸は暗い。大鐘は止まり、楔は床に寝ている。
func lie_dead() -> void:
	super()
	_look.put(true, false)
	if _bell != null:
		_bell.put_quiet()


func _on_died(actor: ActorBase) -> void:
	super(actor)
	if _bell != null:
		_bell.settle()


## 変わり目が終わったか、飛ばした。まだ済んでいない分を、終わりの姿にする。
func _finish_change() -> void:
	_look.put(true, true)
	if _bell != null:
		_bell.put_awake()


# --- 技の選び方 ---


## 届かないと分かっている技を選ばない。走りの速い主人公を短い技で追い回すと、何も起きない間ができるため。
## 遠くにいる相手と、下がっていく相手（振り終わる頃には届かない）には、跳び込みと大鐘だけが残る。
## まわりを回る相手には、横へ動くだけで外れる振り下ろしを減らす（横に薙ぐ二連斬りが増える）。
## 下がっていない相手には、近く（leap_from より内側）で跳ばない。縁などに阻まれている間は、何かは出せるように、この決まりを外す。
func weigh_move(id: StringName, weight: float) -> float:
	var special := get_boss_data().special
	var target := get_target()
	if target == null or get_motor().is_stuck():
		return weight
	var move := DataDB.get_move(actor_id, id)
	var gap := target.global_position - global_position
	gap.y = 0.0
	var leaving := maxf(target.velocity.dot(gap.normalized()), 0.0)
	var flees := leaving > special[&"flee_speed"]
	if id == OldrenToll.TOLL:
		# 大鐘の輪はどこにいても届く。逃げる相手には多く、懐の相手には少なく出す（構えの 1.6 秒は、懐から斬れる）。
		return weight * (special[&"flee_toll"] if flees else special[&"near_toll"] if gap.length() < NEAR else 1.0)
	if id == LEAP:
		return weight if flees or gap.length() >= special[&"leap_from"] else 0.0
	if flees and not move.active.is_empty():
		return weight if gap.length() + leaving * move.active[0].x <= move.range.y else 0.0
	if gap.length() > move.range.y + special[&"walk_in"]:
		return 0.0
	var circles := target.velocity.slide(gap.normalized()).length() > special[&"flee_speed"]
	return weight * special[&"side_overhead"] if id == OVERHEAD and circles else weight


## 跳び込みと突きの途中からでも段階の変わり目へ入る。膝を着く 0.12 秒までに止まるように、勢いを落とす（膝のまま滑らない）。
func _on_transitioned(from: StringName, to: StringName) -> void:
	super(from, to)
	if from == ATTACK:
		_toll.stop()
	if to == ACT:
		velocity = velocity.limit_length(KNEEL_SPEED)
	elif from == ACT and is_fighting() and get_phase() > 1:
		_finish_change()


# --- クリップの合図（data/README.md） ---

func _on_action_event(event_name: StringName, value: String) -> void:
	super(event_name, value)
	match event_name:
		&"listen":
			_ring_chest_bell()
		&"foot" when get_state() in [ATTACK, ACT]:
			_quake(&"king_step", _get_bone_point(FEET.get(value, FEET["R"])))
		&"strike":
			_quake(&"king_land", global_position)
		&"knee":
			_quake(&"king_knee", _get_bone_point(KNEES.get(value, KNEES["R"])))
		&"sit":
			_quake(&"king_knee", global_position)
			_look.light(0.0, LIGHT_OUT)
		&"brace", &"draw":
			_quake(&"king_step", _get_bone_point(SWORD, TIP))
		&"wedge":
			_quake(&"king_hilt", _get_bone_point(SWORD, HILT))
			if _bell != null:
				_bell.drop_wedge(value.to_int())
		&"unwrap":
			var parts := value.split_floats(",")
			_look.unwrap(parts[0], parts[1])
		&"tongue":
			var parts := value.split_floats(",")
			_look.light(parts[0], parts[1])
			if _bell != null:
				_bell.awaken(parts[1])
				_bell.expect_toll(FIRST_TOLL.x, FIRST_TOLL.y)
		&"sfx" when value == RINGING:
			_look.ring()
			if get_state() == ACT and _bell != null:
				_bell.toll()
				_bell.shed_salt()
				WorldPart.shake(&"king_toll")
		&"floor_glow" when get_state() == ATTACK:
			if value == "on":
				_toll.begin(DataDB.get_move(actor_id, get_anim().get_clip()))
			else:
				_toll.calm()
		&"plant" when get_state() == ATTACK:
			_quake(&"king_step", _get_bone_point(SWORD, TIP))
			_toll.plant(_get_bone_point(SWORD, TIP))


## 床の粉と、近いほど強い揺れ。
func _quake(kind: StringName, at: Vector3) -> void:
	var feel := DataDB.get_feel(kind)
	for effect: StringName in feel.effects:
		Fx.spawn_sized(effect, Vector3(at.x, global_position.y + FLOOR_LIFT, at.z), Vector3.UP, feel.size)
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
