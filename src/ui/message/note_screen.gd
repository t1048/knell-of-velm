class_name NoteScreen
extends UiScreen
## 拾った記録を、その場で読む画面（docs/design/ui.md 6.11 の note）。読んでいる間は遊びを止める。
## params: id … 記録の ID（&"note_a1"）。題は data/items.json、本文は data/text/notes.json。開くと、読んだ印 <区域>.read.<ID> を立てる。

const BOARD := Rect2(400, 120, 1120, 824)
const TITLE := Rect2(560, 156, 880, 64)
const ICON := Rect2(480, 156, 64, 64)
const RULE_Y := 236.0
const BODY := Rect2(480, 264, 984, 630)  ## 30 px × 32 字と、右の線。42 px × 15 行
const DIM := 0.45
const ACCEPT_WAIT := 0.35  ## 拾ったボタンの連打で閉じない

var _age: float = 0.0
var _body := ScrollText.new()
var _bar := HintBar.new()


## 読んだ印。&"note_a1" → &"a.read.note_a1"。
static func get_read_flag(id: StringName) -> StringName:
	return StringName("%s.read.%s" % [String(id).trim_prefix("note_").left(1), id])


func open(params: Dictionary) -> void:
	super(params)
	var id: StringName = params["id"]
	GameState.set_flag(get_read_flag(id))
	add_backing(DIM)
	# 文字を大きくしたら、横へだけ広げる。縦は送って読む
	var wider := BODY.size.x * (UiStyle.text_scale - 1.0) * 0.5
	var board_rect := BOARD.grow_individual(wider, 0.0, wider, 0.0)
	var board := put(Control.new(), board_rect)
	board.draw.connect(func() -> void: UiShapes.draw_board(board, Rect2(Vector2.ZERO, board_rect.size), 0.92))
	var icon := TextureRect.new()
	icon.texture = load(HudSlots.ITEM_PATH % "note") as Texture2D
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	put(icon, Rect2(ICON.position - Vector2(wider, 0.0), ICON.size))
	var title := Label.new()
	title.theme_type_variation = &"UiHeading"
	title.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	title.text = DataDB.get_item(id).name
	put(title, Rect2(TITLE.position - Vector2(wider, 0.0), TITLE.size + Vector2(wider * 2.0, 0.0)))
	var rule := ColorRect.new()
	rule.color = UiStyle.RULE
	put(rule, Rect2(BODY.position.x - wider, RULE_Y, BODY.size.x + wider * 2.0, 2.0))
	_body.set_text(DataDB.get_text(id))
	put(_body, BODY.grow_individual(wider, 0.0, wider, 0.0))
	put(_bar, Rect2(400, 964, 1120, 56))


func accept() -> void:
	if _age >= ACCEPT_WAIT:
		ui.close_top()


func click(at: Vector2) -> StringName:
	var action := super(at)
	return &"" if action == &"ui_scroll" else action


func on_move(step: Vector2i, _held: float) -> void:
	_body.scroll(step.y)


func on_scroll(lines: float) -> void:
	_body.scroll(lines)


func _process(delta: float) -> void:
	super(delta)
	_age += delta
	var hints: Array[Array] = [[&"ui_accept", &"hint_close"]]
	if _body.get_overflow() > 0.0:
		hints.push_front([&"ui_scroll", &"hint_scroll"])
	_bar.set_hints(hints)
