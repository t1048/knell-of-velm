extends EnemyState
## 決まった道を往復する。道は Path3D の点か、子に並べた Marker3D。端で少し止まる。

const PAUSE := 1.5
const ARRIVED := 0.4
const LEVEL := 1.0  ## 高さの差がこれを超えたら、真下や真上にいても着いていない m

var _points := PackedVector3Array()
var _index: int = 0
var _step: int = 1
var _pause: float = 0.0


func enter(from: StringName, _params: Dictionary) -> void:
	_points = _read_points()
	_pause = 0.0
	if from != EnemyBase.RETURN:
		_index = 0
		_step = 1
	if _points.is_empty():
		machine.force(EnemyBase.IDLE)


func physics_update(delta: float) -> void:
	_pause = maxf(_pause - delta, 0.0)
	if _pause > 0.0:
		motor.stand(delta)
		return
	var gap := _points[_index] - enemy.global_position
	if Vector2(gap.x, gap.z).length() > ARRIVED:
		motor.go_to(_points[_index], get_walk_speed(), delta)
		return
	motor.stand(delta)
	if absf(gap.y) > LEVEL:
		machine.force(EnemyBase.RETURN)  # 道のある階にいない。持ち場へ戻ってやり直す
		return
	if _index + _step < 0 or _index + _step >= _points.size():
		_step = -_step
		_pause = PAUSE
	_index = clampi(_index + _step, 0, _points.size() - 1)


func can_notice() -> bool:
	return true


func can_rest() -> bool:
	return true


func _read_points() -> PackedVector3Array:
	var found := PackedVector3Array()
	var node := enemy.get_node_or_null(enemy.patrol_path)
	if node is Path3D:
		var path := node as Path3D
		for index: int in path.curve.point_count:
			found.append(path.global_transform * path.curve.get_point_position(index))
	elif node != null:
		for child: Node in node.get_children():
			if child is Node3D:
				found.append((child as Node3D).global_position)
	return found
