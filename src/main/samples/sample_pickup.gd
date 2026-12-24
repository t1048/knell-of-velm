extends SamplePart
## 拾い物の見本。どの向きからでも拾える。澄み水の器なので、拾うと飲める数が 1 増える。
## 本物は、印（set_flag）と中身（add_item）を同じフレームで変えてから request_autosave を呼ぶ（save.md 2 章）。

@export var item_id: StringName = &"clear_vessel"


func _ready() -> void:
	_place("echo_pool", ["echo_pool_b"])


func can_interact(_player: Player) -> bool:
	return visible


func interact(player: Player) -> void:
	super(player)
	GameState.add_item(item_id)
	visible = false
