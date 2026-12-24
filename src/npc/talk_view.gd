class_name TalkView
extends Camera3D
## 話している間のカメラの位置。Npc の子。カメラ自身は映さず、CameraRig.set_override に渡す。
## 主人公の肩の後ろから、相手の顔と両方の体を、会話の板より上に映す。壁があれば、別の側か近くへ寄る。

const ANGLES: Array[float] = [50.0, 38.0, 66.0, 84.0]  ## 相手から主人公への向きを 0 とした、カメラの角度 度。先の物ほど望ましい
const DISTANCES: Array[float] = [3.1, 2.6, 2.1]
const RISE := 0.35  ## 見る点からの高さ m
const FOV := 42.0
const SHARE := 0.30  ## 見る点の、画面の中央からの上ずれ。画面の高さの半分に対する割合（下は会話の板）
const NEAR_NPC := 0.62  ## 見る点を、主人公から相手へこの割合だけ寄せる
const PLAYER_EYE := 1.45  ## 主人公の顔の高さ m
const ROOM := 0.25  ## 壁からこれだけ離す m


## npc_eye は相手の顔、player は主人公の足もと、from は今のカメラの位置（近い側を選んで、大きく回らない）。
func aim(npc_eye: Vector3, player: Vector3, from: Vector3) -> void:
	fov = FOV
	var way := player - npc_eye
	way.y = 0.0
	way = way.normalized() if way.length() > 0.05 else global_basis.z
	var subject := (player + Vector3.UP * PLAYER_EYE).lerp(npc_eye, NEAR_NPC)
	var first := 1.0 if way.cross(from - subject).y >= 0.0 else -1.0
	var at := subject + _get_offset(way, ANGLES[0] * first, DISTANCES[-1])
	for distance: float in DISTANCES:
		var found := false
		for angle: float in ANGLES:
			for side: float in [first, -first]:
				var spot := subject + _get_offset(way, angle * side, distance)
				if not found and _is_clear(subject, spot):
					at = spot
					found = true
		if found:
			break
	var view := Basis.looking_at(subject - at)
	global_transform = Transform3D(view * Basis(Vector3.RIGHT, -atan(SHARE * tan(deg_to_rad(FOV) * 0.5))), at)


func _get_offset(way: Vector3, angle: float, distance: float) -> Vector3:
	return way.rotated(Vector3.UP, deg_to_rad(angle)) * distance + Vector3.UP * RISE


func _is_clear(subject: Vector3, spot: Vector3) -> bool:
	var ball := SphereShape3D.new()
	ball.radius = ROOM
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = ball
	query.collision_mask = CameraBoom.WALL_MASK
	query.transform.origin = subject
	query.motion = spot - subject
	return get_world_3d().direct_space_state.cast_motion(query)[0] >= 1.0
