extends Node
## 起動シーンの根。区域と体は World の下、画面は UiRoot の下に置く（architecture.md 3.2）。
# STUB: CORE-6 … CameraRig・LevelLoader・UiRoot を実物に替え、Game.register_main(self) を呼ぶ。

@onready var world: Node3D = $World
@onready var levels: Node3D = $World/Levels
@onready var actors: Node3D = $World/Actors
