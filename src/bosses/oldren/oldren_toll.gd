class_name OldrenToll
extends RefCounted
## 沈王の 2 段階目の輪: 大鐘の衝撃波（bell_toll）と、響き割りの小さな輪（toll_slam）。床の合図・大鐘の振り・輪の出る時刻をそろえる。
## 値は data/bosses.json の special。時刻は技の時計で数えるので、王が打たれて止まる間は、合図も鐘も一緒に待つ。
## 床の合図は、輪が出る瞬間に濃い所の端まで染まる。大鐘の輪は一面へ行くので端の線が無く、響き割りは 5 m に線が出る。

const TOLL := &"bell_toll"
const SLAM := &"toll_slam"
const SOUND := &"oldren_toll"
const REACH := 20.0  ## 大鐘の輪の届く m。場の縁より外まで
const POOL := 3.4  ## 大鐘の下の、濃く染まる広さ m（鐘の口と同じ）
const EYE := 1.0  ## 大鐘の真下は、この広さだけ当たらない m。輪が足もとから出るので、どちらへ転がっても抜けられないため
const RING_HEIGHT := 1.2
const RING_GLOW := 1.8
const SLAM_AHEAD := 1.0  ## 響き割りの剣が刺さる所。体の中心から前へ m
const SLAM_KEEP := 0.75  ## 前進は相手のこれだけ手前で止まる（states/attack.gd の KEEP）
const FOLLOW := 9.0  ## 刺さる所の合図が、向き直りに付いていく速さ m/s

var _king: BossBase
var _held: Array[Resource] = []  ## シェーダー。離すと捨てられて、次に出る時に描き方の用意をやり直す（1 コマ約 90 ms 止まる）
var _bell: GreatBell  ## 無い場所（鐘を吊っていない場）では null。輪は王の足元から出る
var _limit: float = 15.0  ## 場の縁。中心から m
var _move: MoveData
var _floor: TollFloor
var _began: float = 0.0  ## 床が染まり始めた、技の秒
var _ring_at: float = -1.0  ## 次の輪が出る、技の秒。負なら無い
var _again: bool = false  ## もう 1 本出る
var _planted: bool = false
var _spot: Vector3  ## 響き割りの輪の中心


func setup(king: BossBase, bell: GreatBell, limit: float) -> void:
	_king = king
	_held = [load(TollFloor.SHADER), load(RingWave.SHADER), load(SaltChips.SHADER)]
	_bell = bell
	_limit = limit


## 床の合図が始まった。輪の出る時刻もここで決める。
func begin(move: MoveData) -> void:
	var special := _king.get_boss_data().special
	_move = move
	_began = _king.get_anim().get_time()
	_planted = false
	_ring_at = move.active[0].x
	_again = false
	if move.id == TOLL:
		_again = _king.get_health_ratio() <= special[&"toll_double_below"]
		_spot = _bell.get_floor_point() if _bell != null else _king.global_position
	else:
		_ring_at += special[&"slam_ring_delay"]
		_spot = _guess_spot()
	_drop_floor()
	_floor = TollFloor.new()
	_add(_floor, _spot)
	if move.id == TOLL:
		_floor.start(POOL, _limit, true, RingWave.DANGER)
	else:
		_floor.start(special[&"slam_ring_radius"], special[&"slam_ring_radius"] + 0.4, false, RingWave.DANGER)


## 剣が床に刺さった。響き割りの輪は、ここから出る。
func plant(at: Vector3) -> void:
	if _move != null and _move.id == SLAM:
		_planted = true
		_spot = Vector3(at.x, _king.global_position.y, at.z)


## 刻みごと。time は技の経過秒。
func follow(time: float, delta: float) -> void:
	if _move == null:
		return
	if _move.id == SLAM and is_instance_valid(_floor) and _ring_at >= 0.0:
		if not _planted:
			_spot = _guess_spot()
		_floor.global_position = _floor.global_position.move_toward(_spot, FOLLOW * delta)
	if _ring_at < 0.0:
		return
	if is_instance_valid(_floor):
		_floor.set_fill(inverse_lerp(_began, _ring_at, time))
	if _move.id == TOLL and _bell != null:
		_bell.expect_toll(_ring_at - time)
	if time >= _ring_at - 0.0001:
		_send(time)


## 技が終わったか、止められた。まだ出ていない輪はやめる。走っている輪は残る。
func stop() -> void:
	if _move != null and _move.id == TOLL and _ring_at >= 0.0 and _bell != null:
		_bell.forget_toll()
	_move = null
	_ring_at = -1.0
	_again = false
	_drop_floor()


## 合図の床を消す。もう 1 本出る間は残す。
func calm() -> void:
	if _ring_at < 0.0:
		_drop_floor()


func _send(time: float) -> void:
	var special := _king.get_boss_data().special
	var ring := RingWave.new()  # 色は、防げない敵の輪なので自動で赤橙
	ring.glow = RING_GLOW
	ring.ignores_walls = true
	var hit := _king.get_combat().make_hit(_move, 0)
	hit.guardable = false
	hit.parryable = false
	var reach := REACH
	if _move.id == SLAM:
		reach = special[&"slam_ring_radius"]
		hit.damage *= special[&"slam_ring_share"]
		hit.poise_damage *= special[&"slam_ring_share"]
		hit.weight = Defs.HitWeight.HEAVY
		hit.damage_type = Defs.DamageType.RESONANCE
	if _move.id == TOLL:
		ring.hit_span = Vector2(EYE, INF)
	_add(ring, _spot)
	ring.start(hit, reach, special[&"toll_speed"], RING_HEIGHT, special[&"toll_thickness"])
	if is_instance_valid(_floor):
		_floor.sweep(special[&"toll_speed"])
	WorldPart.shake(&"king_toll" if _move.id == TOLL else &"king_ring")
	_ring_at = -1.0
	if _move.id != TOLL:
		return
	if _bell != null:
		_bell.toll()
	if time > _move.active[0].x + 0.5:
		AudioManager.play_sfx_at(SOUND, _king.get_lock_point())  # 1 回目は、技の events が鳴らす
	if _again:
		_again = false
		_began = time
		_ring_at = _move.active[0].x + special[&"toll_double_interval"]
		if is_instance_valid(_floor):
			_floor.rewind()


## 区域に置く。段階の変わり目と撃破・復帰で消える。
func _add(thing: Node3D, at: Vector3) -> void:
	thing.add_to_group(BossBase.SHOT_GROUP)
	_king.get_parent().add_child(thing)
	thing.global_position = at


func _drop_floor() -> void:
	if is_instance_valid(_floor):
		_floor.fade_out()
	_floor = null


## 剣が刺さるはずの所。前進は、相手の手前で止まる分だけ短くなる。
func _guess_spot() -> Vector3:
	var time := _king.get_anim().get_time()
	var lunge := _move.lunge
	var left := lunge.z * (1.0 - clampf(inverse_lerp(lunge.x, lunge.y, time), 0.0, 1.0))
	var target := _king.get_target()
	if target != null:
		var gap := target.global_position - _king.global_position
		gap.y = 0.0
		left = minf(left, maxf(gap.length() - SLAM_KEEP, 0.0))
	return _king.global_position + _king.get_facing() * (left + SLAM_AHEAD)
