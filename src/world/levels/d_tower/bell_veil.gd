extends Node
## 霧の外にいる間は、大鐘を描かない（D-039: 大鐘の全身は、霧を抜けた時に初めて見せる）。
## 口は低いが、大階段から見上げると、霧ごしに形が透けて見えるため。霧が閉じた（戦い）か、消えた（撃破の後）なら、いつでも描く。

@export var bell: NodePath  ## GreatBell
@export var gate: NodePath  ## 入る霧（FogGate）

@onready var _bell := get_node(bell) as Node3D
@onready var _gate := get_node(gate) as FogGate


func _ready() -> void:
	process_priority = 1  # カメラが動いた後


func _process(_delta: float) -> void:
	_bell.visible = _gate.is_gone() or _gate.is_sealed() or not _is_outside()


## 主人公かカメラの、どちらかが霧の外にいる。
func _is_outside() -> bool:
	var player := Game.get_player()
	var rig := Game.get_camera()
	if player == null or rig == null:
		return true
	return _gate.to_local(player.global_position).z > 0.0 or _gate.to_local(rig.get_camera().global_position).z > 0.0
