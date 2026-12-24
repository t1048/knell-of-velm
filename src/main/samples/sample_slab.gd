extends SamplePart
## 碑文の板の見本。体は向くだけで、動きは無い（action は look）。読む間は操作を止める。


func _ready() -> void:
	_place("read_slab", ["read_slab_a", "read_slab_a_marks"])


# STUB: UI-3 … 碑文の形（kind = "read"）ができたら、それで開く。
func interact(player: Player) -> void:
	super(player)
	Game.set_scripted(true)
	var board := Game.get_ui().open_screen(&"message", {"kind": "alert", "text": "見本の碑文。\n火のある鐘を打てば、休める。"}) as MessageScreen
	await board.answered
	Game.set_scripted(false)
