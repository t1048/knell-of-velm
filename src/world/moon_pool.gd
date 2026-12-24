class_name MoonPool
extends SpotLight3D
## 雲の切れ間から差す、月だまり。まだ眠っている灯鐘へ目を導く。灯ると薄れて、灯の暖かい光に場所を譲る。
## 向きは月（art.md 4 章）と同じにし、灯鐘から 22 m 離して置く。影なし。

const LIT_SHARE := 0.12  ## 灯った後に残す明るさ
const FADE := 3.0  ## 秒

@export var bell_id: StringName


func _ready() -> void:
	if GameState.is_bell_lit(bell_id):
		light_energy *= LIT_SHARE
	else:
		Events.bell_lit.connect(_on_bell_lit)


func _on_bell_lit(id: StringName) -> void:
	if id == bell_id:
		Events.bell_lit.disconnect(_on_bell_lit)
		create_tween().tween_property(self, ^"light_energy", light_energy * LIT_SHARE, FADE).set_trans(Tween.TRANS_SINE)
