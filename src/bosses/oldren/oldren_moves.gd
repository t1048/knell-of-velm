class_name OldrenMoves
extends BossBase
## 沈王オルドレン（combat.md 14 章）。固有なのは、離れた相手・下がる相手への跳び込みの選び方、重い体が床に着く粉と揺れ、
## 弔い布の頭（段階で替わる部品）。登場で主人公の小鐘が鳴るのはイゼルと同じ。
## 技の時刻は data/moves/oldren.json、選び方・段階・演出は data/bosses.json。跳び込みの止まり方は states/boss_attack.gd。
##
## STUB: BOS-5 … 2 段階目。足す所は、この中の「BOS-5」の印。技 4 つは、data/bosses.json の 2 段階目の weights で 0 にして、
## 抽選に出ないようにしてある（weights の行を消すと出る）。合図 floor_glow・plant・pull・drag・unwrap・tongue は、まだ読んでいない。

const LEAP := &"king_leap"
const OVERHEAD := &"king_overhead"
const SHROUD := "Shroud"  ## 1 段階目の頭（弔い布）
const BARE := "Bare"  ## 2 段階目の頭
const SWORD := &"WeaponR"
const TIP := Vector3(0.0, 1.72, 0.0)  ## 剣先。骨 SWORD から m
const HILT := Vector3(0.0, -0.45, 0.0)  ## 柄頭
const FEET: Dictionary[String, StringName] = {"L": &"LeftFoot", "R": &"RightFoot"}
const KNEES: Dictionary[String, StringName] = {"L": &"LeftLowerLeg", "R": &"RightLowerLeg"}
const KNEEL_SPEED := 4.0  ## 変わり目に持ち込む速さの上限 m/s
const FLOOR_LIFT := 0.06
const QUAKE_RANGE := 14.0  ## 主人公がこれより遠ければ、揺れも振動も無い m


func reset_to_spawn() -> void:
	super()
	_show_head()


## 届かないと分かっている技を選ばない。走りの速い主人公を短い技で追い回すと、何も起きない間ができるため。
## 遠くにいる相手と、下がっていく相手（振り終わる頃には届かない）には、跳び込みだけが残る。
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
	if id == LEAP:
		return weight if flees or gap.length() >= special[&"leap_from"] else 0.0
	if flees and not move.active.is_empty():
		return weight if gap.length() + leaving * move.active[0].x <= move.range.y else 0.0
	if gap.length() > move.range.y + special[&"walk_in"]:
		return 0.0
	var circles := target.velocity.slide(gap.normalized()).length() > special[&"flee_speed"]
	return weight * special[&"side_overhead"] if id == OVERHEAD and circles else weight


## .glb には 2 つの頭が両方入っている。
## BOS-5: 段階の変わり目で布をほどき（合図 unwrap）、胸の舌を光らせる（tongue）。手本は tools/preview/oldren_stage.gd。
## 倒した後（lie_dead も）は、2 段階目の頭のまま残す。
func _show_head() -> void:
	(get_anim().find_child(SHROUD, true, false) as Node3D).show()
	(get_anim().find_child(BARE, true, false) as Node3D).hide()


## 跳び込みと突きの途中からでも段階の変わり目へ入る。膝を着く 0.12 秒までに止まるように、勢いを落とす（膝のまま滑らない）。
func _on_transitioned(from: StringName, to: StringName) -> void:
	super(from, to)
	if to == ACT:
		velocity = velocity.limit_length(KNEEL_SPEED)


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
		&"brace", &"draw":
			_quake(&"king_step", _get_bone_point(SWORD, TIP))
		&"wedge":
			_quake(&"king_hilt", _get_bone_point(SWORD, HILT))  # BOS-5: 頭上の楔 value 番が抜けて落ちる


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
