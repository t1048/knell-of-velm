class_name MessageScreen
extends UiScreen
## 答えを待つ板（docs/design/ui.md 6.11）。確認（confirm）と知らせ（alert）。
## 碑文と短い文は ReadBoard（UiRoot.show_reading）、記録は NoteScreen、会話は DialogueScreen。
## params: kind、text、accept（進むボタンの文）、cancel（やめる・閉じるボタンの文）。
## 答えは answered。閉じてから出るので、受けた側はすぐ次の画面を開いてよい。UiRoot.ask を使うと 1 行で書ける。

signal answered(accepted: bool)

const BOARD := Rect2(560, 380, 800, 320)
const PAD := 64.0
const LINE := 46.0
const BUTTON := Vector2(320, 64)
const BUTTON_GAP := 32.0
const DIM := 0.6

var _done: bool = false
var _text: Label


func _init() -> void:
	super()
	pauses_game = false  # 呼んだ画面に従う
	covers = false
	open_sound = &""
	close_sound = &""


func open(params: Dictionary) -> void:
	super(params)
	add_backing(DIM)
	_text = Label.new()
	_text.theme_type_variation = &"UiItemText"
	_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_text.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_text.text = params.get("text", "")
	var rect := _get_board()
	var board := put(Control.new(), rect)
	board.draw.connect(func() -> void: UiShapes.draw_board(board, Rect2(Vector2.ZERO, rect.size)))
	put(_text, Rect2(rect.position + Vector2(PAD, 28), Vector2(rect.size.x - PAD * 2.0, rect.size.y - 140.0)))
	var middle := rect.get_center().x
	var y := rect.end.y - 104.0
	if params.get("kind", "alert") == "confirm":
		_add_button(params["cancel"], Vector2(middle - BUTTON_GAP * 0.5 - BUTTON.x, y), false)
		_add_button(params["accept"], Vector2(middle + BUTTON_GAP * 0.5, y), true)
	else:
		_add_button(params.get("cancel", DataDB.get_text(&"hint_close")), Vector2(middle - BUTTON.x * 0.5, y), false)


## 残りの秒など、開いた後に変わる文。行の数と幅は変えない。
func set_text(text: String) -> void:
	_text.text = text


## 答えないまま外から閉じられたら、やめたのと同じ。
func close() -> void:
	super()
	if not _done:
		_done = true
		answered.emit(false)


func _add_button(text: String, at: Vector2, accepted: bool) -> void:
	var button := UiItem.new(text)
	button.centered = true
	button.accepted.connect(_answer.bind(accepted))
	put(button, Rect2(at, BUTTON))


func _answer(accepted: bool) -> void:
	_done = true
	ui.close_top()
	answered.emit(accepted)


## 文字を大きくしたときは、文に合わせて板も広げる。
func _get_board() -> Rect2:
	var lines := _text.text.split("\n")
	var wide := 0.0
	for line: String in lines:
		wide = maxf(wide, UiStyle.get_text_width(line, UiStyle.SIZE_ITEM))
	var room := Vector2(maxf(BOARD.size.x, wide + PAD * 2.0 + 16.0),
			maxf(BOARD.size.y, lines.size() * LINE * UiStyle.text_scale + 172.0))
	return Rect2(BOARD.get_center() - room * 0.5, room)
