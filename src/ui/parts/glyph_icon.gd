class_name GlyphIcon
extends Control
## アクション 1 つ（か組）のボタンの絵。触った機器と割り当てが変わると、自分で描き直す。
## 大きさは高さだけを決める。幅は絵に合わせて変わり、align の側を動かさない。

@export var action: StringName:
	set(value):
		action = value
		_refresh()
@export var glyph_height: float = 40.0:
	set(value):
		glyph_height = value
		_refresh()
@export_range(0.0, 1.0) var align: float = 0.5  ## 0 = 左の端を position に合わせる、0.5 = 中央

var _art: GlyphTexture


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	InputDevice.kind_changed.connect(func(_kind: InputDevice.Kind) -> void: _refresh())
	InputDevice.bindings_changed.connect(_refresh)
	_refresh()


func get_glyph_width() -> float:
	return _art.get_wide(glyph_height) if _art != null else 0.0


func _refresh() -> void:
	if not is_node_ready():
		return
	_art = GlyphTexture.new(action)
	custom_minimum_size = Vector2(get_glyph_width(), glyph_height)
	queue_redraw()


func _draw() -> void:
	_art.paint(get_canvas_item(), Vector2(-get_glyph_width() * align, 0.0), glyph_height)
