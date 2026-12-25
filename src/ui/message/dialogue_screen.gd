class_name DialogueScreen
extends UiScreen
## 会話の板（docs/design/ui.md 6.10）。名前と文を 1 行ずつ出し、終わると finished を 1 回だけ出す。
## params:
##   name … 話し手の名前
##   lines … 文の並び（Array か PackedStringArray）。1 つが 1 回の送り。34 字 × 3 行まで
##   choices … 省略できる。最後の文の後に、板の中に並べる物 [[ID, 文言のキー], …]。3 つまで。いちばん下が「離れる」
## 決定の 1 回目で文を全部出し、2 回目で次へ。戻るは残りを飛ばして終える（店や強化を開かない）。攻撃を受けるか、外から閉じられても、そこで終わる（INTERRUPTED）。
## 使い方（操作を止めるのは呼ぶ側）:
##   Game.set_scripted(true)
##   var result: StringName = await (Game.get_ui().open_screen(&"dialogue", {…}) as DialogueScreen).finished
##   Game.set_scripted(false)

## result は、最後まで聞いた DONE・飛ばした SKIPPED・聞けなかった INTERRUPTED・選んだ物の ID のどれか。閉じてから出るので、すぐ次の画面を開いてよい。
signal finished(result: StringName)

const DONE := &"done"
const SKIPPED := &"skipped"
const INTERRUPTED := &"interrupted"  ## 攻撃を受けた・倒れた・区域が替わった。自分で飛ばしたのではないので、聞いたことにしない
const NAME := Rect2(320, 740, 480, 48)
const BOARD := Rect2(320, 800, 1280, 208)
const TEXT_AT := Vector2(48, 24)
const LINE := 48.0
const EDGE := 16.0  ## 板の上下の端が消える幅
const DARK := 0.80
const SPEED := 40.0  ## 1 秒に出す字
const TICK := 4  ## この字数ごとに音を 1 つ
const REPEAT_WAIT := 0.12  ## 文が替わってすぐの連打では、出し切らない
const MARK := Vector2(1212, 160)  ## 送りの印。板の左上から
const MARK_HEIGHT := 32.0
const GLYPH_WAIT := 1.2  ## 出し切ってから、押すボタンの絵が出るまで
const ROW := 64.0
const CHOICES_X := 88.0

var _name: String
var _lines: Array[String] = []
var _choices: Array = []
var _turn: int = 0  ## 今の文の番号。文の数と同じなら、選ぶ所
var _letters: float = 0.0
var _age: float = 0.0  ## 今の文が出始めてからの秒
var _full: float = -1.0  ## 今の文を出し切ってからの秒。まだなら負
var _done: bool = false
var _cue_sfx: StringName = &""
var _cue_times: Array[float] = []
var _cue_wait: float = 0.0
var _cue_at: Vector3 = Vector3.ZERO
var _cue_age: float = 0.0
var _cue_next: int = 0
var _board := Control.new()
var _label := GlyphLabel.new(UiStyle.SIZE_ITEM, LINE)
var _glyph := GlyphIcon.new()


func _init() -> void:
	super()
	pauses_game = false
	covers = false
	open_sound = &""
	close_sound = &""


func open(params: Dictionary) -> void:
	super(params)
	Events.hit_landed.connect(_on_hit_landed)
	_name = params.get("name", "")
	_lines.assign(params.get("lines", []))
	_choices = params.get("choices", [])
	var cue: Dictionary = params.get("cue", {})
	if not cue.is_empty():
		_cue_sfx = StringName(str(cue.get("sfx", "")))
		for t: Variant in cue.get("times", []):
			_cue_times.append(float(t))
		_cue_wait = float(cue.get("wait", 0.0))
		_cue_at = params.get("cue_at", Vector3.ZERO)
	_board.draw.connect(_draw_board)
	put(_board, _get_rect())
	_label.position = TEXT_AT
	_label.size = _board.size - TEXT_AT * 2.0 + Vector2(16.0, EDGE)
	_board.add_child(_label)
	_glyph.action = &"ui_accept"
	_glyph.glyph_height = 36.0
	_glyph.align = 1.0
	_glyph.position = _board.size - BOARD.size + MARK + Vector2(-26.0, -2.0)
	_glyph.modulate.a = 0.0
	_board.add_child(_glyph)
	if _lines.is_empty():
		_show_choices.call_deferred()
	elif _is_cueing():
		_label.visible_characters = 0
	else:
		_show_line()


## 答えないまま外から閉じられた（倒れた・区域が替わった）。
func close() -> void:
	_stop_cue()
	super()
	if not _done:
		_done = true
		finished.emit(INTERRUPTED)


func accept() -> void:
	if _done:
		return
	if _is_cueing():
		_stop_cue()
		_show_line()
		return
	if _is_choosing():
		super()
	elif _full < 0.0:
		if _age >= REPEAT_WAIT:
			_letters = INF
	elif _turn + 1 < _lines.size():
		_turn += 1
		AudioManager.play_ui(&"ui_move")
		_show_line()
	elif _choices.is_empty():
		_finish(DONE)
	else:
		_show_choices()


func on_cancel() -> bool:
	if not _done:
		AudioManager.play_ui(&"ui_cancel")
		_finish(_choices[-1][0] if _is_choosing() else SKIPPED)
	return false


## 文が出ている間は、どこを押しても送る。
func click(at: Vector2) -> StringName:
	if _is_choosing():
		return super(at)
	accept()
	return &""


func _process(delta: float) -> void:
	super(delta)
	# 縦に長い画面では、画面の下の端に合わせる（左の知らせと重ならない）
	_board.position.y = _get_rect().position.y + maxf(size.y - UiStyle.DESIGN.y, 0.0) * 0.5
	if _done or _is_choosing():
		return
	if _is_cueing():
		_cue_age += delta
		while _cue_next < _cue_times.size() and _cue_age >= _cue_times[_cue_next]:
			_cue_next += 1
			if _cue_sfx != &"":
				AudioManager.play_sfx_at(_cue_sfx, _cue_at)
		if _cue_age >= _cue_wait:
			_stop_cue()
			_show_line()
		_board.queue_redraw()
		return
	_age += delta
	var total := _label.get_total_character_count()
	if _full < 0.0:
		var before := _label.visible_characters
		_letters += SPEED * delta
		_label.visible_characters = mini(floori(_letters), total) if _letters < total else -1
		if _letters >= total:
			_full = 0.0
		elif floori(before / float(TICK)) != floori(_label.visible_characters / float(TICK)):
			AudioManager.play_ui(&"ui_text")
	else:
		_full += delta
	_glyph.modulate.a = clampf((_full - GLYPH_WAIT) / 0.3, 0.0, 1.0)
	_board.queue_redraw()


func _show_line() -> void:
	_label.set_glyph_text(_lines[_turn])
	_label.visible_characters = 0
	_letters = 0.0
	_age = 0.0
	_full = -1.0


func _is_choosing() -> bool:
	return _turn >= _lines.size()


func _is_cueing() -> bool:
	return _cue_wait > 0.0


func _stop_cue() -> void:
	_cue_wait = 0.0
	_cue_next = _cue_times.size()


func _show_choices() -> void:
	if _done:
		return
	if _choices.is_empty():
		_finish(DONE)
		return
	_turn = _lines.size()
	_label.hide()
	_glyph.hide()
	var top := (_board.size.y - ROW * _choices.size()) * 0.5
	var rope := UiRope.new()
	_board.add_child(rope)
	rope.position = Vector2(CHOICES_X - 40.0, EDGE)
	rope.size = Vector2(24.0, _board.size.y - EDGE * 2.0)
	for i: int in _choices.size():
		var item := UiItem.new(DataDB.get_text(_choices[i][1]))
		_board.add_child(item)
		item.position = Vector2(CHOICES_X, top + ROW * i)
		item.size = Vector2(560.0 * UiStyle.text_scale, ROW)
		item.accepted.connect(_finish.bind(_choices[i][0]))
	select(get_first_focus() as UiItem, true)
	AudioManager.play_ui(&"ui_move")
	_board.queue_redraw()


## 操作できないまま倒されないよう、攻撃を受けたら終える。
func _on_hit_landed(_hit: HitData, result: HitResult) -> void:
	if result.outcome not in [Defs.Outcome.NONE, Defs.Outcome.EVADED] and is_instance_valid(result.target) and result.target is Player:
		_finish(INTERRUPTED)


func _finish(result: StringName) -> void:
	if _done:
		return
	_stop_cue()
	_done = true
	ui.close_top()
	finished.emit(result)


## 下の端を動かさずに、文字の大きさに合わせて広げる。
func _get_rect() -> Rect2:
	var room := BOARD.size * Vector2(UiStyle.text_scale, UiStyle.text_scale)
	return Rect2(BOARD.get_center().x - room.x * 0.5, BOARD.end.y - room.y, room.x, room.y)


func _draw_board() -> void:
	var dark := Color(UiStyle.PANEL, DARK)
	var clear := Color(UiStyle.PANEL, 0.0)
	var ys: Array[float] = [-EDGE, EDGE, _board.size.y - EDGE, _board.size.y + EDGE]
	var colors: Array[Color] = [clear, dark, dark, clear]
	for i: int in 3:
		_board.draw_polygon(PackedVector2Array([Vector2(0, ys[i]), Vector2(_board.size.x, ys[i]),
				Vector2(_board.size.x, ys[i + 1]), Vector2(0, ys[i + 1])]),
				PackedColorArray([colors[i], colors[i], colors[i + 1], colors[i + 1]]))
	var name_y := NAME.get_center().y - BOARD.position.y - 4.0
	UiStyle.draw_band(_board, Rect2(0.0, name_y - 30.0 * UiStyle.text_scale, NAME.size.x, 60.0 * UiStyle.text_scale), 0.6, 48.0, 10.0)
	UiStyle.draw_text(_board, _name, Vector2(TEXT_AT.x, name_y), UiStyle.SIZE_ITEM, UiStyle.ROPE)
	var under := name_y + 28.0 * UiStyle.text_scale
	_board.draw_line(Vector2(0, under), Vector2(NAME.size.x, under), Color(UiStyle.ROPE, 0.7), 2.0)
	if _full >= 0.0 and not _is_choosing():
		var swing := 14.0 * sin(_full * TAU * 0.9) * exp(-fmod(_full, 2.6) * 1.4)
		UiShapes.draw_bell(_board, _board.size - BOARD.size + MARK, MARK_HEIGHT, UiStyle.ROPE, UiStyle.PANEL, swing)
