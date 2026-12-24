class_name DeathScreen
extends UiScreen
## 死亡の画面（docs/design/ui.md 6.14）。「鐘は、途絶えた」を画面の中央に出す。落下死も同じ。
## 少し待つか、決定で finished を出す。閉じるのは、暗くなってから Game。

signal finished

const RECT := Rect2(360, 480, 1200, 120)
const BANNER_SIZE := 64  ## 大きな知らせの文字 px
const APPEAR := 0.6
const STAY := 1.9  ## 開いてから暗くなり始めるまで
const SKIP_WAIT := 0.4  ## 倒れる前からの連打では飛ばさない
const LINE := 260.0  ## 文の両側へ伸びる線
const LINE_GAP := 40.0

var _age: float = 0.0
var _done: bool = false
var _text := DataDB.get_text(&"banner_death")
var _banner := Control.new()
var _bar := HintBar.new()


func _init() -> void:
	super()
	pauses_game = false
	open_sound = &"ui_death"
	close_sound = &""


func open(params: Dictionary) -> void:
	super(params)
	_banner.draw.connect(_draw_banner)
	put(_banner, RECT)
	put(_bar, Rect2(160, 964, 1600, 56))
	_bar.modulate.a = 0.0
	_bar.set_hints([[&"ui_accept", &"hint_back"]])


## 外から閉じられても、待っている Game を残さない。
func close() -> void:
	super()
	_finish()


func on_cancel() -> bool:
	return false


func accept() -> void:
	if _age >= SKIP_WAIT and not _done:
		AudioManager.play_ui(&"ui_accept")
		_finish()


func click(_at: Vector2) -> StringName:
	accept()
	return &""


func _process(delta: float) -> void:
	super(delta)
	_age += delta
	_banner.queue_redraw()
	_bar.modulate.a = clampf((_age - SKIP_WAIT) / APPEAR, 0.0, 1.0)
	if _age >= STAY:
		_finish()


func _finish() -> void:
	if not _done:
		_done = true
		finished.emit()


## 音が途切れるように、線は文から離れるほど薄い。
func _draw_banner() -> void:
	var shown := smoothstep(0.0, 1.0, clampf(_age / APPEAR, 0.0, 1.0))
	var middle := RECT.size * 0.5
	var half := UiStyle.get_text_width(_text, BANNER_SIZE) * 0.5
	UiStyle.draw_band(_banner, Rect2(-RECT.position.x, -20.0, UiStyle.DESIGN.x, RECT.size.y + 40.0), 0.5 * shown, 700.0)
	UiStyle.draw_text(_banner, _text, middle, BANNER_SIZE, Color(UiStyle.TEXT, shown), HORIZONTAL_ALIGNMENT_CENTER)
	for side: float in [-1.0, 1.0]:
		var from := middle + Vector2(side * (half + LINE_GAP), 0.0)
		var to := from + Vector2(side * LINE * shown, 0.0)
		_banner.draw_polyline_colors(PackedVector2Array([from, to]),
				PackedColorArray([Color(UiStyle.TEXT_WEAK, 0.9 * shown), Color(UiStyle.TEXT_WEAK, 0.0)]), 2.0, true)
