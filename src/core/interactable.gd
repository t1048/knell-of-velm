class_name Interactable
extends Area3D
## 調べられる物の土台（architecture.md 4.7）。プレイヤーの調べる範囲に見つけられる側。
## 継いだクラスは can_interact と interact を上書きし、interact の中で super(player) を呼ぶ。

signal interacted(player: Player)

const INTERACTABLE_LAYER := 1 << 6  ## 物理レイヤー 7

@export var prompt_key: StringName  ## data/text/ui.json のキー
@export var focus_priority: int = 0  ## 重なったときに大きいほうを選ぶ


# _ready でなく _init で決める。継いだクラスが _ready を書いても消えない。
func _init() -> void:
	collision_layer = INTERACTABLE_LAYER
	collision_mask = 0
	monitoring = false


func can_interact(_player: Player) -> bool:
	return true


func interact(player: Player) -> void:
	if can_interact(player):
		interacted.emit(player)
