class_name PlayerState
extends ActorState
## 主人公の状態の土台。1 刻みに decide（次へ移るかの判断）→ physics_update（動き）の順で 1 回ずつ呼ばれる。
## 判断を先にするので、移った状態はその刻みから動き、体の時計とクリップの時計がそろう。

var player: Player:
	get:
		return actor as Player

@onready var tuning := DataDB.get_player()


func decide() -> void:
	pass


func is_invulnerable() -> bool:
	return false
