class_name Inscription
extends Interactable
## 床の碑文（world.md 8 章、story.md 5 章）。踏むか、そばで調べると、石の板に文が出る。操作は止めない。
## 書く値は flag_id だけ。文は data/text/ui.json の、印と同じ名前のキー。読むと印が立つ（何度でも読める）。

@export var flag_id: StringName  ## 読んだ印で、文のキーも兼ねる。&"a.read.move" など
@export var part: PackedScene
@export var cracked: bool = false  ## 割れた版の石板
@export var kit: Material  ## 区域の材質


func _init() -> void:
	super()
	action = &"look"
	prompt_key = &"prompt_read"
	underfoot = 0.9


func _ready() -> void:
	if not ProgressData.is_flag(flag_id):
		push_error("Inscription %s: 印の形が違う: %s" % [name, flag_id])
	var shape := "read_slab_b" if cracked else "read_slab_a"
	WorldPart.place(self, part, [shape, shape + "_marks"], kit)


func interact(player: Player) -> void:
	super(player)
	GameState.set_flag(flag_id)
	Game.get_ui().show_reading(DataDB.get_text(flag_id), self)
