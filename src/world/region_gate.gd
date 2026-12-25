class_name RegionGate
extends Node3D
## 区域の境の通路（architecture.md 11 章、world.md 7 章）。同じ場面を、両方の区域の Zones に原点で置く。
## 端の扉 DoorA・DoorB のうち、今の区域の側だけが開く。中央を越えると、後ろの扉を閉じ切ってから
## LevelLoader に入れ替えを頼み、入れ替わった先の区域の通路が、次の扉を開ける。だから、入れ替えは必ず密室の中で起きる。
## 主人公のいる側は、Area3D でなく通路の部屋の箱（Geometry の sides）で調べる。入れ替えの瞬間に途切れないため。

enum Place { OUTSIDE, HOME, MIDDLE, FAR }

const GROUP := &"region_gate"
const PASSAGE_ROOM := &"crypt"
const PASSAGE_AMBIENCE := &"passage"
const LEAVE_MARGIN := 0.4  ## 通路を出たとみなす、箱からの距離 m

@export var region_a: StringName
@export var region_b: StringName
@export var flags_a: Array[StringName] = []  ## この印が全部立つまで、A の側の扉は開かない
@export var flags_b: Array[StringName] = []
@export var open_range: float = 3.5  ## 外から近づいて、扉が開き始める距離 m
@export var shut_range: float = 9.0  ## 外へ離れて、扉が閉じる距離 m
@export var load_range: float = 12.0  ## 扉からこの距離で、向こうの区域を裏で読み始める m
@export var drop_range: float = 26.0  ## 使わずに離れたら、読んだ物を捨てる距離 m

var _level: LevelRoot
var _home_side: StringName  ## 今の区域の側。&"a" か &"b"
var _far_region: StringName
var _home_flags: Array[StringName] = []
var _place := Place.OUTSIDE
var _boxes: Array[AABB] = []
var _box_places: Array[Place] = []
var _arrived: bool = false  ## 入れ替わって来たばかり。引き返すまで、元の区域を読まない
var _asked: bool = false  ## 向こうの区域を読むよう頼んだ
var _zone: AmbienceZone
var _kept: bool = false  ## 今の区域の側の扉を、離れても閉じない
var _kept_from_start: bool = false  ## 区域に入る前から開いていた。動きも音も無しで開けておく

@onready var _geometry := $Geometry as LevelGeometry


func _ready() -> void:
	add_to_group(GROUP)
	_level = _find_level()
	if _level == null or not _level.region_id in [region_a, region_b]:
		push_error("RegionGate %s: 置いた区域が、結ぶ区域のどちらでもない" % name)
		set_physics_process(false)
		return
	var at_a := _level.region_id == region_a
	_home_side = &"a" if at_a else &"b"
	_far_region = region_b if at_a else region_a
	_home_flags = flags_a if at_a else flags_b
	for room: StringName in _geometry.rooms:
		_boxes.append(global_transform * _geometry.rooms[room])
		var side: StringName = _geometry.sides.get(room, &"")
		_box_places.append(Place.MIDDLE if side == &"" else (Place.HOME if side == _home_side else Place.FAR))
	_zone = AmbienceZone.new()  # 使わずに捨てる区域で残らないよう、木に入ってから作る
	_zone.name = "Zone"
	_zone.room = PASSAGE_ROOM
	_zone.indoor = true
	_zone.changes_place = true
	_zone.ambience = PASSAGE_AMBIENCE
	add_child(_zone)


## 入れ替わって来たときに LevelLoader が呼ぶ。通路の中の続きから始める。
func arrive() -> void:
	_arrived = true


func is_open() -> bool:
	return _home_flags.all(func(flag: StringName) -> bool: return GameState.has_flag(flag))


## 印がそろったら、今の区域の側の扉を、離れていても開けたままにする（GateReveal）。
## from_start なら、区域を開いたときにもう開いている。通路から入って来たときは、いつもどおり目の前で開く。
func keep_open(from_start: bool = false) -> void:
	_kept = true
	_kept_from_start = from_start


func get_home_door() -> RegionGateDoor:
	return (get_node(^"DoorA") if _home_side == &"a" else get_node(^"DoorB")) as RegionGateDoor


func get_place() -> Place:
	return _place


## その点が通路の中なら、どちらの区域の側か。中央なら今の区域。通路の外なら &""。
func get_region_at(at: Vector3) -> StringName:
	match _find_box(at):
		Place.HOME, Place.MIDDLE:
			return _level.region_id
		Place.FAR:
			return _far_region
	return &""


## 中央か。ここの響き溜まりは、どちらの区域からも見えて拾える。
func is_middle(at: Vector3) -> bool:
	return _find_box(at) == Place.MIDDLE


func _physics_process(_delta: float) -> void:
	var loader := Game.get_loader()
	var player := Game.get_player()
	if player == null or loader == null or loader.get_current() != _level:
		return
	var at := player.global_position
	_move_to(_find_place(at))
	var door := get_home_door()
	var distance := door.global_position.distance_to(at)
	if _place == Place.MIDDLE or _place == Place.FAR:
		_arrived = false
	_update_load(loader, distance)
	if _kept_from_start and loader.is_settled():
		_kept_from_start = false
		if _place == Place.OUTSIDE and not _arrived and is_open():
			door.snap(true)
	if _place == Place.FAR:
		door.close()
		if door.is_shut() and loader.is_ready(_far_region):
			loader.cross_region(_far_region)
	elif not is_open() or not loader.is_settled() or _place == Place.OUTSIDE and distance > shut_range and not _kept:
		door.close()
	elif _place != Place.OUTSIDE or distance < open_range or _kept:
		door.open(at)


## 向こうの区域は、入る前から読み始め、使わずに離れたら捨てる。
## 暗転の移動の途中は頼まない。体はまだ前の場所にあり、読み始めても、立つ所が決まった瞬間に要らなくなる。
func _update_load(loader: LevelLoader, distance: float) -> void:
	if not loader.is_settled():
		return
	var near := _place != Place.OUTSIDE and not _arrived or _place == Place.OUTSIDE and distance < load_range and is_open()
	if near:
		_asked = true
		loader.preload_region(_far_region)
	elif _asked and distance > drop_range:
		_asked = false
		loader.drop_preload(_far_region)


func _find_place(at: Vector3) -> Place:
	var inside := _find_box(at)
	if inside != Place.OUTSIDE:
		return inside
	var point := at + Vector3.UP * 0.5
	if _place != Place.OUTSIDE:  # 境目で行き来しても、出入りを繰り返さない
		for box: AABB in _boxes:
			if box.grow(LEAVE_MARGIN).has_point(point):
				return _place
	return Place.OUTSIDE


func _find_box(at: Vector3) -> Place:
	for index: int in _boxes.size():
		if _boxes[index].has_point(at + Vector3.UP * 0.5):
			return _box_places[index]
	return Place.OUTSIDE


## 通路の音に替え、出たら区域の音へ戻す。同じ区域へ戻ったときも region_entered を出す。
func _move_to(place: Place) -> void:
	if place == _place:
		return
	var was_outside := _place == Place.OUTSIDE
	_place = place
	if was_outside:
		AudioManager.enter_zone(_zone)
	elif place == Place.OUTSIDE:
		_arrived = false
		AudioManager.leave_zone(_zone)
		Events.region_entered.emit(_level.region_id)


func _find_level() -> LevelRoot:
	var node := get_parent()
	while node != null and not node is LevelRoot:
		node = node.get_parent()
	return node as LevelRoot
