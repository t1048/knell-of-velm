class_name EndingSet
extends Node3D
## 結末の場面 1 つの根。区域の地形をそのまま使い、映る部屋だけを残す。置き方は src/ui/ending/README.md。
## 子: Geometry（区域の <名前>_geometry.scn。無くてもよい）、Cast/<組>（人と物。画ごとに見せる組を選ぶ）、
##     Airs/<名前>（EndingAir。光と空）。ほかの子は、いつも見える。

const BODIES := "Body_*"

@export var rooms: PackedStringArray = []  ## 残す部屋。空なら全部
@export var wide: bool = false  ## 遠くから全体を見る。描く限度の距離を外す
@export var far: Array[StringName] = []  ## 遠景（FarScenery）
@export var haze := Color(0.2, 0.298, 0.337)  ## 遠景の裾の霞。空気の霧の色に合わせる

var _since: Dictionary[Node, float] = {}  ## 見えている組 → 始まった時刻
var _air: EndingAir


## 木に入れる前に呼ぶ。映らない部屋と、使わない当たりを捨てる。
func prepare() -> void:
	var geometry := get_node_or_null(^"Geometry") as LevelGeometry
	if geometry == null:
		return
	for room: StringName in geometry.rooms.keys():
		var node := geometry.get_node_or_null(NodePath(room))
		if node != null and not rooms.is_empty() and not rooms.has(String(room)):
			node.free()
	for body: Node in geometry.find_children(BODIES, "StaticBody3D", true, false):
		body.free()
	if wide:
		for batch: Node in geometry.find_children("*", "GeometryInstance3D", true, false):
			(batch as GeometryInstance3D).visibility_range_end = 0.0
	geometry.prepare()


func _ready() -> void:
	if not far.is_empty():
		var scenery := FarScenery.new()
		scenery.name = "Far"
		add_child(scenery)
		scenery.show_pieces(far)
		scenery.set_haze(haze)
	Game.get_loader().get_sky().quality.prepare(self)
	leave()


func enter(shot: EndingData.Shot, camera: Camera3D, time: float) -> void:
	show()
	process_mode = Node.PROCESS_MODE_INHERIT
	for air: Node in get_node(^"Airs").get_children():
		(air as Node3D).visible = air.name == shot.air
		if air.name == shot.air:
			_air = air as EndingAir
			_air.fill(camera)
	var cast := get_node_or_null(^"Cast")
	for group: Node in cast.get_children() if cast != null else []:
		var wanted := shot.cast.has(String(group.name))
		if wanted and not _since.has(group):
			_since[group] = shot.at
			_set_live(group as Node3D, true)
			for actor: EndingActor in _get_actors(group):
				actor.begin(time - shot.at)
		elif not wanted:
			_since.erase(group)
			_set_live(group as Node3D, false)


## 映らない間は、描かず、動かさない。
func leave() -> void:
	hide()
	process_mode = Node.PROCESS_MODE_DISABLED
	_since.clear()


## 人の動きを時刻に合わせる。
func follow(time: float) -> void:
	for group: Node in _since:
		for actor: EndingActor in _get_actors(group):
			actor.follow(time - _since[group])


func _set_live(group: Node3D, live: bool) -> void:
	group.visible = live
	group.process_mode = Node.PROCESS_MODE_INHERIT if live else Node.PROCESS_MODE_DISABLED


func _get_actors(group: Node) -> Array[EndingActor]:
	var actors: Array[EndingActor] = []
	for child: Node in group.get_children():
		if child is EndingActor:
			actors.append(child as EndingActor)
	return actors
