class_name FinalChoice
extends Interactable
## 結末を選ぶ所（architecture.md 5.9、story.md 9 章）。大鐘の綱（knell）と、張り出しの先（silence）。使うと確認の板を開く。
## 綱が下り切るまでは使えず、案内も出ない。「やめる」なら何も変わらない。流れと保存は Game.play_ending が受け持つ。
## 原点は床。どちらを向いていても使えるよう、underfoot を reach と同じにして置く。

@export var ending_id: StringName  ## &"knell" か &"silence"
@export var bell: NodePath  ## 同じ区域の GreatBell
@export var reach: float = 1.6  ## 選べる範囲の半径 m

var _asking: bool = false

@onready var _bell := get_node(bell) as GreatBell


func _init() -> void:
	super()
	action = &"look"


func _ready() -> void:
	var shape := CylinderShape3D.new()
	shape.radius = reach
	shape.height = ZONE_HEIGHT
	var zone := CollisionShape3D.new()
	zone.shape = shape
	zone.position.y = ZONE_MIDDLE
	add_child(zone)


func can_interact(_player: Player) -> bool:
	return not _asking and _bell.is_rope_down()


func interact(player: Player) -> void:
	super(player)
	if can_interact(player) and Game.get_mode() == Game.Mode.PLAYING:
		_ask(player)


## 板を開いている間に、結末の場面を裏で読んでおく（読まないと、初めての起動で暗いままの時間が数秒延びる）。
func _ask(player: Player) -> void:
	_asking = true
	Game.prepare_ending(ending_id)
	Game.set_scripted(true)
	player.get_looks().set_at_ease(true)
	var goes := await Game.get_ui().ask(StringName("confirm_" + ending_id))
	if not is_inside_tree():
		return
	_asking = false
	if goes:
		Game.play_ending(ending_id)
	elif is_instance_valid(player):
		player.get_looks().set_at_ease(false)
		Game.set_scripted(false)
