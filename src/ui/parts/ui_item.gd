class_name UiItem
extends Control
## 選べる物 1 つ（docs/design/ui.md 1・2 章）。左に文、右に値。選ばれると、光の帯・下線・右ずれが付く。
## 別の形にしたいときは継いで _draw_face を上書きする（例: SlotCard）。選択と決定の仕組みはそのまま使える。
## 決定は accepted。reason に文を入れると使えない項目になり、押したときに denied と、下に理由が出る。

signal accepted
signal denied

const ROW := 72.0  ## 一覧の 1 行の高さ
const SHIFT := 16.0  ## 選んだ項目の右ずれ
const EASE := 0.10
const RING_SECONDS := 0.25
const DENY_SECONDS := 2.5

@export var text: String:
	set(value):
		text = value
		queue_redraw()
@export var value_text: String:  ## 右ぞろえの値
	set(value):
		value_text = value
		queue_redraw()
@export var centered: bool = false  ## 確認の板のボタン

var reason: String:
	set(value):
		reason = value
		queue_redraw()

var _selected: bool = false
var _light: float = 0.0  ## 選ばれている度合い 0〜1
var _ring: float = 0.0
var _deny: float = 0.0


func _init(label: String = "") -> void:
	text = label
	mouse_filter = Control.MOUSE_FILTER_IGNORE  # 当たりは UiRoot が見る


func _ready() -> void:
	resized.connect(queue_redraw)


func is_selected() -> bool:
	return _selected


## UiScreen.select が呼ぶ。
func set_selected(on: bool) -> void:
	_selected = on
	_deny = 0.0
	queue_redraw()


## 決定。UiScreen が呼ぶ。
func accept() -> void:
	if reason != "":
		_deny = DENY_SECONDS
		AudioManager.play_ui(&"ui_denied")
		denied.emit()
		queue_redraw()
		return
	_ring = RING_SECONDS
	AudioManager.play_ui(&"ui_accept")
	accepted.emit()


## 継いだ側が、出来事を目立たせるときにも使う波紋。
func ring() -> void:
	_ring = RING_SECONDS


## 選択の鐘を下げる高さ（自分の上の端から）。
func get_bell_y() -> float:
	return size.y * 0.5


func _process(delta: float) -> void:
	var wanted := 1.0 if _selected else 0.0
	if _light == wanted and _ring <= 0.0 and _deny <= 0.0:
		return
	_light = move_toward(_light, wanted, delta / EASE)
	_ring = maxf(_ring - delta, 0.0)
	_deny = maxf(_deny - delta, 0.0)
	queue_redraw()


func _draw() -> void:
	_draw_face()
	if _ring > 0.0:
		var spread := 1.0 - _ring / RING_SECONDS
		var middle := size * 0.5 if centered else Vector2(-30.0, get_bell_y())
		draw_arc(middle, lerpf(18.0, 96.0, spread), 0.0, TAU, 64, Color(UiStyle.ROPE, 0.9 * (1.0 - spread)), 3.0, true)


func _draw_face() -> void:
	var middle := size.y * 0.5
	var color := UiStyle.TEXT_WEAK.lerp(UiStyle.TEXT, _light)
	if reason != "":
		color = UiStyle.DISABLED.lerp(UiStyle.TEXT_WEAK, _light)
	if centered:
		UiShapes.draw_glow(self, Rect2(Vector2.ZERO, size), 0.42 * _light, true)
		UiStyle.draw_text(self, text, size * 0.5, UiStyle.SIZE_ITEM, color, HORIZONTAL_ALIGNMENT_CENTER)
		var half := size.x * 0.5 * _light
		draw_line(Vector2(size.x * 0.5 - half, size.y), Vector2(size.x * 0.5 + half, size.y), UiStyle.ROPE, 3.0)
		if _light < 1.0:
			draw_line(Vector2(0, size.y), Vector2(size.x, size.y), Color(UiStyle.RULE, 1.0 - _light), 2.0)
		return
	var left := SHIFT * _light
	UiShapes.draw_glow(self, Rect2(-32.0, 6.0, size.x + 32.0, size.y - 12.0), 0.42 * _light)
	var wide := UiStyle.get_text_width(text, UiStyle.SIZE_ITEM)
	var line := middle + UiStyle.get_size(UiStyle.SIZE_ITEM) * 0.5 + 9.0
	UiStyle.draw_text(self, text, Vector2(left, middle), UiStyle.SIZE_ITEM, color)
	if _light > 0.0:
		draw_line(Vector2(left, line), Vector2(left + wide * _light, line), UiStyle.ROPE, 4.0)
	if value_text != "":
		UiStyle.draw_text(self, value_text, Vector2(size.x - 16.0, middle), UiStyle.SIZE_BODY, color, HORIZONTAL_ALIGNMENT_RIGHT)
	if reason != "":
		UiShapes.draw_salt_line(self, Vector2(left - 6.0, middle), wide + 12.0)
		if _deny > 0.0:
			UiStyle.draw_text(self, reason, Vector2(left, size.y + 10.0), UiStyle.SIZE_NOTE,
					Color(UiStyle.TEXT, minf(_deny / 0.3, 1.0)))
