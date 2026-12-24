class_name GateReveal
extends Camera3D
## 鐘を打った後、離れた所の門が開くのを、短い間だけ見せる（world.md 4 章の水門 B-f）。置いた位置と向きと視野角が、そのまま画になる。
## 印が立つと門は開き始め、そのまま開けておく。敵に追われている間は、画面を奪わない（門は開く）。

const OPEN_AT := 1.3  ## 印が立ってから、門が動き出すまで 秒
const SHOW_AT := 1.9  ## 画が替わるまで。鐘を打つ動き（印の後 0.8 秒）が終わってから

@export var flag_id: StringName
@export var gate: NodePath  ## 同じ区域の RegionGate
@export var seconds: float = 1.5

var _showing: bool = false

@onready var _gate := get_node(gate) as RegionGate


func _ready() -> void:
	if GameState.has_flag(flag_id):
		_gate.keep_open(true)
	else:
		Events.flag_changed.connect(_on_flag_changed)
	tree_exiting.connect(_stop)


func is_showing() -> bool:
	return _showing


func _on_flag_changed(flag: StringName, value: bool) -> void:
	if not value or flag != flag_id:
		return
	var tween := create_tween()  # この場面が無くなれば、続きも無くなる
	tween.tween_interval(OPEN_AT)
	tween.tween_callback(_gate.keep_open)
	tween.tween_interval(SHOW_AT - OPEN_AT)
	tween.tween_callback(_start)
	tween.tween_interval(seconds)
	tween.tween_callback(_stop)


func _start() -> void:
	var player := Game.get_player()
	if player == null or not player.is_alive() or Game.get_mode() != Game.Mode.PLAYING or _is_hunted():
		return
	_showing = true
	Game.set_scripted(true)
	Game.get_camera().set_override(self, 0.0)


func _stop() -> void:
	if not _showing:
		return
	_showing = false
	if Game.get_camera() != null:
		Game.get_camera().set_override(null, 0.0)
	Game.set_scripted(false)


func _is_hunted() -> bool:
	return get_tree().get_nodes_in_group(&"enemy").any(func(node: Node) -> bool:
		return node is EnemyBase and (node as EnemyBase).is_alive() and (node as EnemyBase).is_aggro())
