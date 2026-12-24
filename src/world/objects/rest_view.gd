class_name RestView
extends Camera3D
## 灯鐘で休む間のカメラの位置。RestBell の子。カメラ自身は映さず、CameraRig.set_override に渡す。
## 灯鐘とひざまずいた主人公を斜めから見て、画面の右寄りに置く（左はメニューの文字）。壁があれば、別の側か近くへ寄る。

const SUBJECT := Vector3(0.0, 1.12, 0.62)  ## 鐘と主人公の間。灯鐘から見た位置
const ANGLES: Array[float] = [58.0, -58.0, 74.0, -74.0, 40.0, -40.0]  ## 灯鐘の正面からの角度 度。先の物ほど望ましい
const DISTANCES: Array[float] = [4.5, 3.6, 2.8]
const HEIGHT := 0.55  ## 見る点からの高さ m
const FOV := 48.0
const SHARE := 0.42  ## 見る点の、画面の中央からの右ずれ。画面の幅の半分に対する割合
const ROOM := 0.3  ## 壁からこれだけ離す m


func aim() -> void:
	fov = FOV
	var bell := (get_parent() as Node3D).global_transform.orthonormalized()
	var subject := bell * SUBJECT
	var at := bell * _get_offset(ANGLES[0], DISTANCES[-1])
	for distance: float in DISTANCES:
		var found := false
		for angle: float in ANGLES:
			var spot := bell * _get_offset(angle, distance)
			if _is_clear(subject, spot):
				at = spot
				found = true
				break
		if found:
			break
	var window := get_viewport().get_visible_rect().size
	var across := tan(deg_to_rad(FOV) * 0.5) * window.x / window.y
	var view := Basis.looking_at(subject - at)
	global_transform = Transform3D(Basis(Vector3.UP, atan(SHARE * across)) * view, at)


func _get_offset(angle: float, distance: float) -> Vector3:
	return SUBJECT + Basis(Vector3.UP, deg_to_rad(angle)) * Vector3(0.0, 0.0, distance) + Vector3.UP * HEIGHT


## 見る点から位置まで、球を動かして何にも当たらないか。灯鐘そのものと人は数えない。
func _is_clear(subject: Vector3, spot: Vector3) -> bool:
	var ball := SphereShape3D.new()
	ball.radius = ROOM
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = ball
	query.collision_mask = CameraBoom.WALL_MASK
	query.transform.origin = subject
	query.motion = spot - subject
	var own: Array[RID] = []
	for body: Node in get_parent().find_children("*", "CollisionObject3D", true, false):
		own.append((body as CollisionObject3D).get_rid())
	query.exclude = own
	return get_world_3d().direct_space_state.cast_motion(query)[0] >= 1.0
