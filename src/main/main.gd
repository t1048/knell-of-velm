extends Node
## 起動シーンの根。区域と体は World の下、画面は UiRoot の下に置く（architecture.md 3.2）。
## 各部品は Game の get_camera・get_ui・get_loader から使う。


func _ready() -> void:
	Game.register_main(self)
