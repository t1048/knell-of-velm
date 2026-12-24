class_name SeeThrough
extends Node
## カメラと主人公の間に入った板（開いた扉の葉）を、薄く透けさせる。葉の子に付ける。
## 開いた葉には当たりが無く、カメラは壁として避けない。避けると、戸口を抜けるたびに画面が主人公へ飛び込むため。

const CLEAR := 0.88  ## 間にある間の透け具合。1 で見えない
const FADE_IN := 0.12  ## 透けるまで 秒
const FADE_OUT := 0.3
const MARGIN := 0.3  ## 板の外の、これだけ手前から透け始める m
const NEAR := 9.0  ## カメラからこれより遠い板は調べない m
const CHEST := 1.1
const HEAD := 1.7

var _leaf: MeshInstance3D
var _parts: Array[GeometryInstance3D] = []
var _box: AABB
var _clear: float = 0.0


static func watch(leaf: MeshInstance3D) -> void:
	var eye := SeeThrough.new()
	eye._leaf = leaf
	leaf.add_child(eye)


func _ready() -> void:
	_box = _leaf.get_aabb().grow(MARGIN)
	_parts = [_leaf]
	for part: Node in _leaf.find_children("*", "GeometryInstance3D", true, false):  # 閂など
		_parts.append(part as GeometryInstance3D)


func _process(delta: float) -> void:
	var wanted := CLEAR if _is_between() else 0.0
	if _clear == wanted:
		return
	_clear = move_toward(_clear, wanted, CLEAR * delta / (FADE_IN if wanted > 0.0 else FADE_OUT))
	for part: GeometryInstance3D in _parts:
		part.transparency = _clear


func _is_between() -> bool:
	var camera := get_viewport().get_camera_3d()
	var player := Game.get_player()
	if camera == null or player == null or not _leaf.is_visible_in_tree():
		return false
	var eye := camera.global_position
	if eye.distance_squared_to(_leaf.global_position) > NEAR * NEAR:
		return false
	var into := _leaf.get_global_transform_interpolated().affine_inverse()
	var feet := player.get_global_transform_interpolated().origin
	return [CHEST, HEAD].any(func(height: float) -> bool:
		return _box.intersects_segment(into * eye, into * (feet + Vector3.UP * height)) != null)
