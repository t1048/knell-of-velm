class_name TradeRow
extends UiItem
## 店の一覧の 1 行（docs/design/ui.md 6.8）。絵・名前・残りの数・値段。打ち直しの行は ForgeRow。
## 決定の音と印は、できたかどうかで変わるので、画面の側が出す（accept は知らせるだけ）。

const HIGH := 80.0
const ICON := 56.0
const GAP := 20.0  ## 絵と名前の間
const NOTE_X := 540.0  ## 残りの数の右の端
const RIGHT := 16.0  ## 右の端から値まで
const FLASH := 0.9

var id: StringName  ## 空の一覧の「売れる物がない」の行は &""
var note: String  ## 残りの数
var price: int = 0  ## 0 なら出さない
var closed: bool = false  ## もう買えない。塩の線を引く
var _icon: Texture2D  ## 絵が無い物は null
var _flash: float = 0.0


func _init(of_id: StringName, label: String) -> void:
	super(label)
	id = of_id
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_icon = load_icon(id)


static func load_icon(of_id: StringName) -> Texture2D:
	var path := HudSlots.ITEM_PATH % of_id
	return load(path) as Texture2D if of_id != &"" and ResourceLoader.exists(path) else null


func accept() -> void:
	accepted.emit()


## 売り買い・打ち直しができた。
func flash() -> void:
	_flash = FLASH
	ring()


func _process(delta: float) -> void:
	super(delta)
	if _flash > 0.0:
		_flash = maxf(_flash - delta, 0.0)
		queue_redraw()


func _draw_face() -> void:
	var middle := size.y * 0.5
	_draw_name(ICON, middle, middle)
	if id == &"":
		return
	var color := _get_color()
	UiStyle.draw_text(self, note, Vector2(NOTE_X, middle), UiStyle.SIZE_NOTE, color, HORIZONTAL_ALIGNMENT_RIGHT)
	var right := size.x - RIGHT
	if value_text != "":
		UiStyle.draw_text(self, value_text, Vector2(right, middle), UiStyle.SIZE_BODY, UiStyle.TEXT, HORIZONTAL_ALIGNMENT_RIGHT)
	elif price > 0:
		var number := UiStyle.format_number(price)
		UiStyle.draw_text(self, number, Vector2(right, middle), UiStyle.SIZE_NUMBER, color, HORIZONTAL_ALIGNMENT_RIGHT)
		_draw_echo(Vector2(right - UiStyle.get_text_width(number, UiStyle.SIZE_NUMBER) - 48.0, middle), color)


func _get_color() -> Color:
	return UiStyle.DISABLED.lerp(UiStyle.TEXT_WEAK, _light) if closed else UiStyle.TEXT_WEAK.lerp(UiStyle.TEXT, _light)


## 光の帯・絵・名前・選択の下線。picture は絵の一辺、name_y は名前の高さ、icon_y は絵の中央の高さ。
func _draw_name(picture: float, icon_y: float, name_y: float) -> void:
	var left := SHIFT * _light
	UiShapes.draw_glow(self, Rect2(-32.0, 4.0, size.x + 32.0, size.y - 8.0), maxf(0.42 * _light, 0.62 * _flash / FLASH))
	if id != &"":
		var box := Rect2(left, icon_y - picture * 0.5, picture, picture)
		if _icon != null:
			draw_texture_rect(_icon, box, false, Color(1, 1, 1, 0.45 if closed else 1.0))
		else:
			UiShapes.draw_bell(self, Vector2(box.get_center().x, box.position.y + picture * 0.15), picture * 0.65, _get_color())
		left += picture + GAP
	var wide := UiStyle.get_text_width(text, UiStyle.SIZE_ITEM)
	UiStyle.draw_text(self, text, Vector2(left, name_y), UiStyle.SIZE_ITEM, _get_color())
	if _light > 0.0:
		var line := name_y + UiStyle.get_size(UiStyle.SIZE_ITEM) * 0.5 + 6.0
		draw_line(Vector2(left, line), Vector2(left + wide * _light, line), UiStyle.ROPE, 4.0)
	if closed:
		UiShapes.draw_salt_line(self, Vector2(left - 6.0, name_y), wide + 12.0)


## 残響の印。右上の残響と同じ、2 本の波。
func _draw_echo(at: Vector2, color: Color) -> void:
	for row: int in 2:
		var wave := PackedVector2Array()
		for i: int in 17:
			wave.append(at + Vector2(i * 2.0, -5.0 + row * 11.0 + sin(i / 16.0 * TAU) * 3.5))
		draw_polyline(wave, color, 2.5, true)
