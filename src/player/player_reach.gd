class_name PlayerReach
extends Node
## 手の届く物から、今 A ボタンで使う 1 つを選ぶ。Player の子。選んだ物は案内（HUD）に出る。
## 選ぶ条件: 物の範囲の中・正面・今使える・立つ位置まで歩いて行ける（壁や段や穴が間に無い）。
## 休息と会話（needs_calm の物）だけは、戦っていないことも要る。扉や拾い物は、追われていても使える。
## いくつもあれば focus_priority の大きい物、同じなら近くて正面にある物。

const MASK := Interactable.INTERACTABLE_LAYER
const WAIST := 0.9  ## 範囲に入ったかを調べる点の高さ m
const POINT := 0.05
const UNDERFOOT := 0.35  ## これより近い物は、向きを問わない m
const TURN_COST := 0.8  ## いちばん横にある物を、これだけ遠いとみなす m
const KEEP := 0.25  ## 今選んでいる物を、これだけ近いとみなす m（2 つの間で行き来しない）
const LOOKING: Array[StringName] = [&"move", &"dodge", &"attack", &"parry", &"guard_hit", &"land", &"use_item", &"bell_art"]

var _player: Player
var _target: Interactable
var _had: bool = false  ## 選んでいた。物が消えたことを見分ける
var _stand: Transform3D
var _boss: bool = false
var _query := PhysicsShapeQueryParameters3D.new()

@onready var _tuning := DataDB.get_player()


func setup(player: Player) -> void:
	_player = player
	var point := SphereShape3D.new()
	point.radius = POINT
	_query.shape = point
	_query.collision_mask = MASK
	_query.collide_with_areas = true
	_query.collide_with_bodies = false
	Events.boss_started.connect(func(_who: BossBase) -> void: _boss = true)
	Events.boss_ended.connect(func(_id: StringName, _won: bool) -> void: _boss = false)


## 物理の刻みごとに、体が動いた後に 1 回。
func update() -> void:
	var best := _find() if Game.get_mode() == Game.Mode.PLAYING and _player.get_state() in LOOKING else null
	var now: Interactable = _target if is_instance_valid(_target) else null
	if best == now and _had == (best != null):
		return
	_target = best
	_had = best != null
	Events.interact_target_changed.emit(best)


## 無ければ null。
func get_target() -> Interactable:
	return _target if is_instance_valid(_target) else null


## 選んだ物を使うときに立つ所。
func get_stand() -> Transform3D:
	return _stand


## 気づいている敵が近くにいるか、ボスと戦っているか。
func is_fighting() -> bool:
	if _boss:
		return true
	for node: Node in get_tree().get_nodes_in_group(&"enemy"):
		var enemy := node as EnemyBase
		if enemy == null or not enemy.is_alive() or not enemy.is_aggro():
			continue
		var gap := enemy.global_position - _player.global_position
		if Vector2(gap.x, gap.z).length() < _tuning.interact_fight.x and absf(gap.y) < _tuning.interact_fight.y:
			return true
	return false


func _find() -> Interactable:
	_query.transform.origin = _player.global_position + Vector3.UP * WAIST
	var found: Array[Interactable] = []
	var costs: Dictionary[Interactable, float] = {}
	for hit: Dictionary in _player.get_world_3d().direct_space_state.intersect_shape(_query):
		var thing := hit["collider"] as Interactable
		if thing == null or costs.has(thing) or not thing.can_interact(_player):
			continue
		var cost := _get_cost(thing)
		if cost < INF:
			costs[thing] = cost
			found.append(thing)
	if found.any(func(thing: Interactable) -> bool: return thing.needs_calm) and is_fighting():
		found = found.filter(func(thing: Interactable) -> bool: return not thing.needs_calm)
	found.sort_custom(func(a: Interactable, b: Interactable) -> bool:
		return costs[a] < costs[b] if a.focus_priority == b.focus_priority else a.focus_priority > b.focus_priority)
	for thing: Interactable in found:
		if _find_stand(thing):
			return thing
	return null


## 近さと向き。横や背中の側にあれば INF。
func _get_cost(thing: Interactable) -> float:
	var gap := thing.get_aim_point(_player) - _player.global_position
	gap.y = 0.0
	var distance := gap.length()
	var angle := rad_to_deg(_player.get_facing().angle_to(gap)) if distance > maxf(UNDERFOOT, thing.underfoot) else 0.0
	if angle > _tuning.interact_angle:
		return INF
	return distance + TURN_COST * angle / _tuning.interact_angle - (KEEP if thing == get_target() else 0.0)


## 物の答えた候補から、歩いて行ける所を 1 つ選ぶ。
func _find_stand(thing: Interactable) -> bool:
	var data := thing.get_action()
	if data.clip != &"":
		for stand: Transform3D in thing.get_stands(_player):
			if _can_walk(stand.origin):
				_stand = stand
				return true
		if not data.any_side:
			return false
	# その場で使う。向きだけを合わせる。物との間に壁があってはいけない。
	var gap := thing.global_position - _player.global_position
	if absf(gap.y) > WAIST or not _is_open(thing):
		return false
	gap.y = 0.0
	_stand = Transform3D(Basis.looking_at(gap) if gap.length() > maxf(0.05, thing.underfoot) else Basis.looking_at(_player.get_facing()), _player.global_position)
	if data.stand != Vector2.ZERO:  # 話す相手。近すぎれば下がり、遠ければ寄って、決まった間で向き合う
		var apart := thing.global_position - gap.normalized() * data.stand.y
		if _can_walk(Vector3(apart.x, _player.global_position.y, apart.z)):
			_stand.origin = apart
	return true


## まっすぐ歩いて着けるか。物に当たって少し足りない分（interact_slack）は許す。
func _can_walk(to: Vector3) -> bool:
	var motion := to - _player.global_position
	motion.y = 0.0
	var short := motion.length() * (1.0 - BodyProbe.get_free_share(_player, motion, _tuning.step_height))
	if short > _tuning.interact_slack:
		return false
	var at := BodyProbe.follow_floor(_player, motion, _tuning.step_height)
	return at.is_finite() and absf(at.y - to.y) <= _tuning.step_height


## 腰の高さで、物の手前まで見通せるか。物そのものの当たりは、物の側に近い所で当たるので許す。
func _is_open(thing: Interactable) -> bool:
	var from := _player.global_position + Vector3.UP * WAIST
	var aim := thing.get_aim_point(_player)
	var to := Vector3(aim.x, from.y, aim.z)
	var hit := BodyProbe.cast(_player, from, to, BodyProbe.FLOOR_MASK)
	return hit.is_empty() or thing.is_ancestor_of(hit["collider"] as Node)
