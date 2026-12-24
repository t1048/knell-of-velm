class_name Toasts
extends Control
## 左の小さな知らせ（docs/design/ui.md 5.1・5.2）。下に足して、前の物を上へ押し上げる。3 段まで見せ、余りは空くのを待つ。
## 同じ文が出ている間にもう一度来たら、段を増やさず「×2」にする。時間は Notices が advance で進める。

enum Look { PLAIN, LOSS }  ## LOSS は失った・できなかった知らせ。ひびの入って傾いた鐘と、切れた綱で見分ける

const RECT := Rect2(96, 468, 560, 216)
const ROWS := 3
const ROW := 72.0
const PLATE := 60.0  ## 帯の高さ
const ICON := 48.0
const LEFT := 16.0
const GAP := 14.0
const RIGHT := 28.0
const APPEAR := 0.2
const STAY := 3.5
const FADE := 0.4
const SLIDE := 28.0
const PUSH := 480.0  ## 上へ押し上げる速さ px/秒


class Row extends Control:
	var text: String
	var icon: Texture2D
	var look := Look.PLAIN
	var count: int = 1
	var age: float = 0.0
	var bump: float = 0.0  ## 数が増えてからの明るさ
	var label := GlyphLabel.new(UiStyle.SIZE_BODY, 42.0)

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		label.autowrap_mode = TextServer.AUTOWRAP_OFF
		add_child(label)

	func _draw() -> void:
		var x := LEFT + ICON + GAP
		var wide := float(label.get_content_width())
		var number := "×%d" % count if count > 1 else ""
		var tail := UiStyle.get_text_width(number, UiStyle.SIZE_NUMBER) + 14.0 if number != "" else 0.0
		var plate := Rect2(0.0, (ROW - PLATE) * 0.5, x + wide + tail + RIGHT, PLATE)
		UiStyle.draw_band(self, plate, 0.72, 20.0)
		var middle := ROW * 0.5
		var lost := look == Look.LOSS
		var top := Vector2(6.0, plate.position.y + 6.0)
		var bottom := Vector2(6.0, plate.end.y - 6.0)
		if lost:  # 切れた綱
			draw_line(top, Vector2(6.0, middle - 9.0), UiStyle.TEXT_WEAK, 3.0)
			draw_line(Vector2(6.0, middle + 9.0), bottom, UiStyle.TEXT_WEAK, 3.0)
		else:
			draw_line(top, bottom, UiStyle.ROPE, 3.0)
		if icon != null:
			draw_texture_rect(icon, Rect2(LEFT, middle - ICON * 0.5, ICON, ICON), false)
		else:
			UiShapes.draw_bell(self, Vector2(LEFT + ICON * 0.5, middle - 17.0), 34.0, UiStyle.TEXT if lost else UiStyle.ROPE,
					Color(0, 0, 0, 0), -14.0 if lost else 0.0, lost)
		if number != "":
			UiStyle.draw_text(self, number, Vector2(x + wide + 14.0, middle), UiStyle.SIZE_NUMBER,
					UiStyle.TEXT.lerp(UiStyle.ROPE, bump))


var _rows: Array[Row] = []  ## 見えている物。後ろほど新しく、下にある
var _waiting: Array[Row] = []


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	theme = UiStyle.get_theme()
	# 絵の幅が変わるので、GlyphLabel が文を組み直した後に合わせる
	InputDevice.kind_changed.connect(func(_kind: InputDevice.Kind) -> void: _place_labels.call_deferred())
	InputDevice.bindings_changed.connect(func() -> void: _place_labels.call_deferred())


func add(text: String, icon: Texture2D = null, count: int = 1, look: Look = Look.PLAIN) -> void:
	for row: Row in _rows + _waiting:
		if row.text == text and row.look == look and row.age < APPEAR + STAY:
			row.count += count if look == Look.PLAIN else 0
			row.age = minf(row.age, APPEAR)
			row.bump = 1.0
			row.queue_redraw()
			return
	var fresh := Row.new()
	fresh.text = text
	fresh.icon = icon
	fresh.count = count
	fresh.look = look
	_waiting.append(fresh)


func clear() -> void:
	for row: Row in _rows + _waiting:
		row.queue_free()
	_rows.clear()
	_waiting.clear()


func _exit_tree() -> void:
	for row: Row in _waiting:  # まだ木に入っていない
		row.free()
	_waiting.clear()


func advance(delta: float) -> void:
	# 前の物が 1 段上がり切ってから次を出す
	if not _waiting.is_empty() and _rows.size() < ROWS and (_rows.is_empty() or _rows[-1].age >= ROW / PUSH):
		_show(_waiting.pop_front())
	for row: Row in _rows.duplicate():
		row.age += delta
		if row.age >= APPEAR + STAY + FADE:
			_rows.erase(row)
			row.queue_free()
			continue
		var place := _rows.size() - 1 - _rows.find(row)
		var wanted := RECT.size.y - ROW * (place + 1)
		row.position.y = move_toward(row.position.y, wanted, PUSH * delta)
		var come := ease(clampf(row.age / APPEAR, 0.0, 1.0), 0.4)
		row.position.x = -SLIDE * (1.0 - come)
		row.modulate.a = come * (1.0 - clampf((row.age - APPEAR - STAY) / FADE, 0.0, 1.0))
		if row.bump > 0.0:
			row.bump = maxf(row.bump - delta / 0.5, 0.0)
			row.queue_redraw()


func _show(row: Row) -> void:
	_rows.append(row)
	add_child(row)
	row.size = Vector2(RECT.size.x, ROW)
	row.position = Vector2(-SLIDE, RECT.size.y - ROW)
	row.modulate.a = 0.0
	row.label.set_glyph_text(row.text)
	_place_labels()
	AudioManager.play_ui(&"ui_item")


func _place_labels() -> void:
	for row: Row in _rows:
		var tall := float(row.label.get_content_height())
		row.label.size = Vector2(RECT.size.x, tall)
		row.label.position = Vector2(LEFT + ICON + GAP, roundf((ROW - tall) * 0.5))
		row.queue_redraw()
