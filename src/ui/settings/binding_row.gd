class_name BindingRow
extends UiItem
## 割り当て 1 つの行（docs/design/ui.md 6.4）。行動の名前、コントローラーの絵、キーの絵。
## どちらの列を変えるかは画面で 1 つなので、SettingsScreen が on_pad に入れる。

## 列の名前（SettingsScreen）は欄の中央に出る。文字 1.3 倍でも、2 つの名前と、長い行の名前が接しない間を空けてある。
const PAD_CELL := Rect2(536.0, 4.0, 196.0, 52.0)
const KEY_CELL := Rect2(776.0, 4.0, 264.0, 52.0)
const GLYPH := 44.0
const BETWEEN := 14.0  ## 入力が 2 つあるときの間

var action: StringName
var on_pad: bool = true:
	set(value):
		on_pad = value
		queue_redraw()


func _init(of_action: StringName) -> void:
	super(DataDB.get_text("act_" + of_action))
	action = of_action
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


## 移動は、コントローラーでは左スティックのまま。
func is_fixed() -> bool:
	return on_pad and InputBindings.MOVES.has(action)


func accept() -> void:
	accepted.emit()


func _draw_face() -> void:
	super()
	var cell := PAD_CELL if on_pad else KEY_CELL
	if _light > 0.0:
		draw_rect(cell, Color(UiStyle.PANEL, 0.7 * _light))
		draw_rect(cell, Color(UiStyle.ROPE, _light), false, 2.0)
	_draw_side(PAD_CELL, true)
	_draw_side(KEY_CELL, false)


func _draw_side(cell: Rect2, pad: bool) -> void:
	var arts: Array[GlyphTexture] = []
	var wide := 0.0
	for event: InputEvent in InputBindings.get_events(action, pad):
		var art := GlyphTexture.new()
		art.set_parts(GlyphMap.get_event_parts(event, InputDevice.has_playstation_pad()))
		arts.append(art)
		wide += art.get_wide(GLYPH) + (BETWEEN if arts.size() > 1 else 0.0)
	# 欄からはみ出すなら、縮める
	var share := minf(1.0, (cell.size.x - 12.0) / maxf(wide, 1.0))
	var x := cell.get_center().x - wide * share * 0.5
	var color := Color(1, 1, 1, 0.45 if pad and InputBindings.MOVES.has(action) else 1.0)
	for art: GlyphTexture in arts:
		art.paint(get_canvas_item(), Vector2(x, cell.get_center().y - GLYPH * share * 0.5), GLYPH * share, color)
		x += (art.get_wide(GLYPH) + BETWEEN) * share
