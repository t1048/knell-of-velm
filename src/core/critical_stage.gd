class_name CriticalStage
extends RefCounted
## 致命と背後攻撃で、2 体が立つ所と、そこへ寄せる動き（combat.md 7 章）。
## 向きは「攻撃側 → 相手」の線に合わせ、相手はその場で向き直る。間合いは攻撃側が動いて合わせ、下がれなければ相手が動く。
## 壁・段・穴で合わせられないときは find が null を返し、致命は出ない。

const WALL_MASK := 0b100000001  ## world と arena_wall
const ACTOR_MASK := BodyProbe.ACTOR_MASK
const SHARES: Array[float] = [0.0, 0.5, 1.0]  ## 直す間合いのうち、相手が動く割合。前から順に試す
const STILL := 0.03  ## 直す距離がこれ以下なら、足元を調べない m
const LOW_SIGHT := 0.55  ## 2 体の間に腰までの壁が無いかを調べる高さ m
const RIM := 0.25  ## 立つ所のまわりの、床が要る半径 m

var kind: Defs.CriticalKind
var axis: Vector3  ## 攻撃側から相手への水平の向き。長さ 1

var _attacker: ActorBase
var _from: Dictionary[ActorBase, Vector3] = {}
var _spots: Dictionary[ActorBase, Vector3] = {}
var _tuning: PlayerTuning


## gap は 2 体の体の中心の間 m。合わせられなければ null。
static func find(attacker: ActorBase, victim: ActorBase, critical_kind: Defs.CriticalKind, gap: float) -> CriticalStage:
	var tuning := DataDB.get_player()
	var between := victim.global_position - attacker.global_position
	if absf(between.y) > tuning.critical_height or not _is_open(attacker, victim):
		return null
	between.y = 0.0
	var line := between.normalized() if between.length_squared() > 0.0001 else attacker.get_facing()
	var excess := between.length() - gap
	for share: float in SHARES:
		var near := _find_spot(attacker, line * excess * (1.0 - share), tuning)
		var far := _find_spot(victim, -line * excess * share, tuning)
		if near.is_finite() and far.is_finite() and absf(near.y - far.y) <= tuning.critical_height:
			var stage := CriticalStage.new()
			stage.kind = critical_kind
			stage.axis = line
			stage._attacker = attacker
			stage._tuning = tuning
			stage._from = {attacker: attacker.global_position, victim: victim.global_position}
			stage._spots = {attacker: near, victim: far}
			return stage
	return null


## time 秒の所へ向き直らせ、そこへ着く水平の速度を返す。物理の刻みごとに、動かす前に呼ぶ。
func guide(body: ActorBase, time: float, delta: float) -> Vector3:
	var left := _tuning.critical_align_time - time
	var facing := -axis if body != _attacker and kind == Defs.CriticalKind.FRONT else axis
	var turn := rad_to_deg(body.get_facing().angle_to(facing))
	body.turn_toward(facing, turn / maxf(left, delta), delta)
	var share := smoothstep(0.0, _tuning.critical_align_time, time + delta)
	var velocity := (_from[body].lerp(_spots[body], share) - body.global_position) / delta
	velocity.y = 0.0
	return velocity


## 2 体の間に、壁も腰までの壁も無いか。
static func _is_open(attacker: ActorBase, victim: ActorBase) -> bool:
	var low := Vector3.UP * LOW_SIGHT
	return BodyProbe.cast(attacker, attacker.get_lock_point(), victim.get_lock_point(), BodyProbe.FLOOR_MASK | WALL_MASK).is_empty() \
			and BodyProbe.cast(attacker, attacker.global_position + low, victim.global_position + low,
			BodyProbe.FLOOR_MASK | WALL_MASK).is_empty()


## 体を motion だけずらした所。途中と行き先の床が続いていて、壁に当たらないときだけ。だめなら INF。
static func _find_spot(body: ActorBase, motion: Vector3, tuning: PlayerTuning) -> Vector3:
	if motion.length() <= STILL:
		return body.global_position + motion
	if BodyProbe.get_free_share(body, motion, tuning.step_height) < 1.0:
		return Vector3.INF
	var at := BodyProbe.follow_floor(body, motion, tuning.step_height)
	if not at.is_finite():
		return Vector3.INF
	for side: Vector3 in [Vector3.LEFT, Vector3.RIGHT, Vector3.FORWARD, Vector3.BACK]:
		if not BodyProbe.find_floor(body, at + side * RIM, at.y, tuning.step_height).is_finite():
			return Vector3.INF
	return at
