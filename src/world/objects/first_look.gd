class_name FirstLook
extends Node3D
## 近道の扉を初めて開けて出た時に 1 回だけ、見せたい物のほうへカメラを向ける。+Z が外。
## 印が立った後、主人公がこの面を内から外へ越えた時に効く。2 度目からは何もしない。体の向きと操作は変えない。

const HALF_WIDTH := 2.5
const HEIGHT := 3.0

@export var flag_id: StringName  ## 扉の印
@export var target: Vector3  ## 見せたい物。区域の座標
@export var max_turn: float = 26.0  ## 出る向きから回す角度の上限 度。回し過ぎると、カメラが通路の壁に当たる

var _was_inside: bool = false


func _ready() -> void:
	set_physics_process(false)
	Events.flag_changed.connect(_on_flag_changed)


func _on_flag_changed(flag: StringName, value: bool) -> void:
	if value and flag == flag_id:
		_was_inside = false
		set_physics_process(true)


func _physics_process(_delta: float) -> void:
	var player := Game.get_player()
	if player == null:
		return
	var at := to_local(player.global_position)
	if absf(at.x) > HALF_WIDTH or absf(at.y) > HEIGHT:
		_was_inside = false
	elif at.z < 0.0:
		_was_inside = true
	elif _was_inside:
		set_physics_process(false)
		if not Game.get_camera().get_lock_on().is_locked():
			Game.get_camera().recenter(_get_way())


func _get_way() -> Vector3:
	var out := global_basis.z.slide(Vector3.UP).normalized()
	var gap := (target - global_position).slide(Vector3.UP).normalized()
	var limit := deg_to_rad(max_turn)
	return out.rotated(Vector3.UP, clampf(out.signed_angle_to(gap, Vector3.UP), -limit, limit))
