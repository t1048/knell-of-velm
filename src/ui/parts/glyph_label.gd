class_name GlyphLabel
extends RichTextLabel
## 「{dodge} 長押しでダッシュ」の { } を、ボタンの絵に替えて出す文（docs/design/ui.md 7 章）。{move} のような組も使える。
## 触った機器や割り当てが変わると、出ている間でも絵を替える。文字を 1 つずつ出すときは visible_characters（絵は 1 文字と数える）。

const GLYPH := 1.4  ## 絵の高さ。文字の大きさに対する倍率
const SIDE := 6.0  ## 絵の左右に空ける px

var text_size: int = UiStyle.SIZE_ITEM
var line_height: float = 46.0  ## 行の間隔 px。絵のある行は、絵が入るぶんだけ高くなる
var centered: bool = false

var _source: String
var _pattern := RegEx.create_from_string("\\{(\\w+)\\}")


func _init(size_px: int = UiStyle.SIZE_ITEM, line_px: float = 46.0, middle: bool = false) -> void:
	text_size = size_px
	line_height = line_px
	centered = middle
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	scroll_active = false


func _ready() -> void:
	InputDevice.kind_changed.connect(func(_kind: InputDevice.Kind) -> void: _rebuild())
	InputDevice.bindings_changed.connect(_rebuild)
	_rebuild()


func set_glyph_text(new_text: String) -> void:
	_source = new_text
	if is_node_ready():
		_rebuild()


func _rebuild() -> void:
	var font := UiStyle.get_font()
	var real := UiStyle.get_size(text_size)
	add_theme_font_override(&"normal_font", font)
	add_theme_font_size_override(&"normal_font_size", real)
	add_theme_constant_override(&"line_separation", roundi(line_height * UiStyle.text_scale - font.get_height(real)))
	clear()
	if centered:
		push_paragraph(HORIZONTAL_ALIGNMENT_CENTER)
	var from := 0
	for found: RegExMatch in _pattern.search_all(_source):
		add_text(_source.substr(from, found.get_start() - from))
		var art := GlyphTexture.new(StringName(found.get_string(1)))
		var height := roundi(real * GLYPH)
		add_image(art, ceili(art.get_wide(height) + SIDE * 2.0), height, Color.WHITE, INLINE_ALIGNMENT_CENTER)
		from = found.get_end()
	add_text(_source.substr(from))
	if centered:
		pop()
