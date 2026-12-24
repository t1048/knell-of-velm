extends Node
## 最後に触った機器、ボタンの絵、割り当て、振動、切断（architecture.md 5.6・7 章）。
# STUB: INP-1 … 今は機器を見分けず、絵も振動も無い。

@warning_ignore_start("unused_parameter", "unused_signal")

signal kind_changed(kind: Kind)
signal gamepad_lost
signal bindings_changed

enum Kind { KEYBOARD, XBOX, PLAYSTATION }


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func get_kind() -> Kind:
	return Kind.KEYBOARD


## 絵が無ければ null。
func get_glyph(action: StringName) -> Texture2D:
	return null


## 絵が無いときの文字。
func get_glyph_text(action: StringName) -> String:
	return String(action)


# STUB: INP-2 … 今は割り当てを変えない。
## ぶつかった相手の名前を返す。無ければ &""。
func rebind(action: StringName, event: InputEvent) -> StringName:
	return &""


# STUB: INP-2 … 今は割り当てを変えない。
func reset_bindings() -> void:
	pass


## 設定の強さを掛ける。
func vibrate(weak: float, strong: float, seconds: float) -> void:
	pass
