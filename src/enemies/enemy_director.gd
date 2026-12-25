class_name EnemyDirector
extends Node
## 区域に 1 つ置く進行役（architecture.md 5.2、combat.md 12 章）。
## 同時に攻める数と間を絞り、囲む角度を散らし、気づきを仲間へ伝え、遠い敵を休ませる。値は data/enemies.json の common。

const WALL_MASK := 1
const FLANK_SCALE := 1.45  ## 正面に残る仲間（spread_share が 1 より小さい）とは、角度をこの倍だけ空けて横へ回る
const SPARSE_RANGE := 14.0  ## 気づいていない敵は、主人公からこれより遠いか画面の外なら、姿勢を 2 刻みに 1 回だけ作る m
const ENGAGED_RANGE := 7.0  ## 囲む角度を分け合う、相手からの距離 m

var _enemies: Array[EnemyBase] = []
var _holders: Array[EnemyBase] = []  ## 攻める順番を持っている敵
var _clock: float = 0.0
var _last_start: float = -INF  ## 最後に誰かが技を始めた時刻
var _next: int = 0  ## 次に、休ませるかを調べる敵

@onready var _tuning := DataDB.get_enemy_tuning()


func _ready() -> void:
	Events.hit_landed.connect(_on_hit_landed)
	Events.critical_landed.connect(_on_critical_landed)
	_match_map()


func _physics_process(delta: float) -> void:
	_clock += delta
	var player := Game.get_player()
	if player != null and player.is_in_critical():
		_last_start = _clock  # 致命の間と、その後の attack_gap 秒は、誰も技を始めない
	if not _enemies.is_empty():
		_next = (_next + 1) % _enemies.size()
		_update_rest(_enemies[_next])
		update_look(_enemies[_next])


func register(enemy: EnemyBase) -> void:
	if not _enemies.has(enemy):
		_enemies.append(enemy)


func unregister(enemy: EnemyBase) -> void:
	_enemies.erase(enemy)
	_holders.erase(enemy)


## 攻める順番を取る。持っている間は true。使い終えたら release_attack。
func request_attack(enemy: EnemyBase) -> bool:
	if _holders.has(enemy):
		return true
	if _holders.size() >= _tuning.attack_limit:
		return false
	_holders.append(enemy)
	return true


func release_attack(enemy: EnemyBase) -> void:
	_holders.erase(enemy)


## 今、順番を取れるか（取らずに聞くだけ）。
func has_free_turn(enemy: EnemyBase) -> bool:
	return _holders.has(enemy) or _holders.size() < _tuning.attack_limit


## 順番を持つ敵が、今、技を始めてよいか。2 体の攻撃が同時に届かないように間を空ける。
func may_start() -> bool:
	return _clock - _last_start >= _tuning.attack_gap


## 次に誰かが技を始められるまでの残り 秒。始められるなら 0。
func get_start_wait() -> float:
	return maxf(_tuning.attack_gap - (_clock - _last_start), 0.0)


## asker のほかに、同じ target を狙って生きている敵（鐘割りを含み、ボスは除く）が target から reach 以内にいるか。
func has_ally_near(asker: EnemyBase, target: ActorBase, reach: float) -> bool:
	if target == null:
		return false
	for other: EnemyBase in _enemies:
		if other == asker or other is BossBase or not is_instance_valid(other) or not other.is_aggro():
			continue
		if other.get_target() == target and other.global_position.distance_to(target.global_position) <= reach:
			return true
	return false


func note_start() -> void:
	_last_start = _clock


## 相手を囲む角度の、隣との詰まり具合。正なら上から見て左回り、負なら右回りへずれると広がる。度。
func get_spread(enemy: EnemyBase) -> float:
	var target := enemy.get_target()
	if target == null:
		return 0.0
	var mine := _flat(enemy.global_position - target.global_position)
	var push := 0.0
	for other: EnemyBase in _enemies:
		if other == enemy or not other.is_aggro() or other.get_target() != target:
			continue
		var theirs := _flat(other.global_position - target.global_position)
		if theirs.length() > ENGAGED_RANGE or theirs.length_squared() < 0.0001 or mine.length_squared() < 0.0001:
			continue
		var gap := rad_to_deg(theirs.signed_angle_to(mine, Vector3.UP))
		var room := _tuning.spread_angle * (FLANK_SCALE if other.get_enemy_data().spread_share < 1.0 else 1.0)
		if absf(gap) < room:
			# ぴったり同じ向きなら、登録の順で左右に分かれる。
			var side := signf(gap) if absf(gap) > 0.5 else signf(_enemies.find(enemy) - _enemies.find(other))
			push += side * (room - absf(gap))
	return push


## 正面に残る仲間（spread_share が 1 より小さい）と、同じ側に詰まっているか。
func crowds_front(enemy: EnemyBase) -> bool:
	var target := enemy.get_target()
	if target == null or enemy.get_enemy_data().spread_share < 1.0:
		return false
	var mine := _flat(enemy.global_position - target.global_position)
	return _enemies.any(func(other: EnemyBase) -> bool:
		var theirs := _flat(other.global_position - target.global_position)
		return other != enemy and other.is_aggro() and other.get_target() == target \
				and other.get_enemy_data().spread_share < 1.0 and theirs.length() <= ENGAGED_RANGE \
				and rad_to_deg(theirs.angle_to(mine)) < _tuning.spread_angle)


## asker から to までの線の、width m 以内に仲間が立っているか（投げる敵が、仲間の背に当てないように）。
func blocks_lane(asker: EnemyBase, to: Vector3, width: float) -> bool:
	var lane := _flat(to - asker.global_position)
	var way := lane.normalized()
	return _enemies.any(func(other: EnemyBase) -> bool:
		if other == asker or not other.is_alive() or other.is_resting():
			return false
		var gap := _flat(other.global_position - asker.global_position)
		var along := gap.dot(way)
		return along > 0.0 and along < lane.length() and (gap - way * along).length() < width)


## 近い仲間から離れる向きと強さ（0〜1）。
func get_separation(enemy: EnemyBase) -> Vector3:
	var away := Vector3.ZERO
	for other: EnemyBase in _enemies:
		if other == enemy or not other.is_alive() or other.is_resting():
			continue
		var gap := enemy.global_position - other.global_position
		if absf(gap.y) > 1.5:
			continue
		gap.y = 0.0
		var distance := gap.length()
		if distance < _tuning.separation and distance > 0.001:
			away += gap / distance * (1.0 - distance / _tuning.separation)
	return away.limit_length(1.0)


## 気づいた敵が、近くの仲間へ知らせる。壁越しと、伏せている敵には伝わらない。
func call_allies(from: EnemyBase, target: ActorBase) -> void:
	for other: EnemyBase in _enemies:
		if other == from or not _can_listen(other):
			continue
		if from.global_position.distance_to(other.global_position) <= from.get_enemy_data().call_range \
				and not _is_walled(from.get_lock_point(), other.get_lock_point(), from):
			other.get_brain().hear_call(target)


## 地図の目の細かさを、区域のナビのメッシュに合わせる。違うと、つながりが切れてエラーになる。
func _match_map() -> void:
	var region := get_node_or_null(^"../Navigation") as NavigationRegion3D
	if region != null and region.navigation_mesh != null:
		var map := region.get_world_3d().navigation_map
		NavigationServer3D.map_set_cell_size(map, region.navigation_mesh.cell_size)
		NavigationServer3D.map_set_cell_height(map, region.navigation_mesh.cell_height)


## 起きて動いている敵の数（確認用）。
func get_awake_count() -> int:
	var count := 0
	for enemy: EnemyBase in _enemies:
		if enemy.is_alive() and not enemy.is_resting():
			count += 1
	return count


## 戦いの音。走りと同じ距離まで届く。壁越しは半分。
func _on_hit_landed(hit: HitData, result: HitResult) -> void:
	var player := Game.get_player()
	if player != null and player.is_alive() and (hit.attacker == player or result.target == player):
		_spread_noise(player, result.target)


func _on_critical_landed(attacker: ActorBase, target: ActorBase, _kind: Defs.CriticalKind) -> void:
	if attacker is Player:
		_spread_noise(attacker as Player, target)


func _spread_noise(player: Player, target: ActorBase) -> void:
	for enemy: EnemyBase in _enemies:
		if enemy == target or not _can_listen(enemy):
			continue
		var reach := enemy.get_enemy_data().hear_run
		var distance := enemy.global_position.distance_to(player.global_position)
		if distance <= reach and _is_walled(player.get_lock_point(), enemy.get_lock_point(), enemy):
			reach *= 0.5
		if distance <= reach:
			enemy.get_brain().notice(player, &"fight")


func _can_listen(enemy: EnemyBase) -> bool:
	return enemy.is_alive() and not enemy.is_aggro() and not enemy.is_resting() and not enemy.is_dormant()


## 行きと戻りの距離を分け、境目で休んだり起きたりを繰り返さないようにする。
func _update_rest(enemy: EnemyBase) -> void:
	var player := Game.get_player()
	if player == null or not is_instance_valid(enemy):
		return
	var distance := enemy.global_position.distance_to(player.global_position)
	if enemy.is_resting():
		if enemy.is_alive() and distance < _tuning.rest_range.x:
			enemy.set_resting(false)
	elif (distance > _tuning.rest_range.y or not enemy.is_alive()) and enemy.can_rest():
		enemy.set_resting(true)
	if not enemy.is_resting():
		var camera := enemy.get_viewport().get_camera_3d()
		var shown := camera == null or camera.is_position_in_frustum(enemy.get_lock_point())
		enemy.get_anim().set_sparse(not enemy.is_aggro() and (distance > SPARSE_RANGE or not shown))


## 離れた敵は、影を落とさず、粗い形で描く（休んでいる敵も）。
func update_look(enemy: EnemyBase) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera != null and is_instance_valid(enemy) and not enemy is BossBase:
		enemy.get_looks().set_distance(enemy.global_position.distance_to(camera.global_position))


func _is_walled(from: Vector3, to: Vector3, asker: EnemyBase) -> bool:
	return not asker.get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(from, to, WALL_MASK)).is_empty()


func _flat(vector: Vector3) -> Vector3:
	return Vector3(vector.x, 0.0, vector.z)
