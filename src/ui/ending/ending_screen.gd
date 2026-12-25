class_name EndingScreen
extends UiScreen
## 結末の画面（docs/design/ui.md 6.13）。時計を進め、場面（EndingStage）へ時刻を渡し、結びの文と制作の表示を出す。
## 終わるか、決定の長押しで飛ばすと、暗くして finished を出す。保存して題へ戻すのは Game。
## 窓を離れた時・コントローラーが外れた時・ポーズを押した時は、曲も場面も効果音もその場で止まる。用意の間に離れていたら、止まって始まる。

signal finished

const WORDS := Rect2(360, 420, 1200, 240)
const APPEAR := 0.9  ## 言葉が現れる・消える秒
const SKIP_HOLD := 1.0
const END_FADE := 2.0
const END_MUSIC := 2.6
const SKIP_FADE := 1.0
const HELD_SHADE := 0.55  ## 止めている間の暗さ
const SETTLE := 3  ## 始めの暗い中で、字を用意し終えるまで時計を動かさないコマの数
const LINE := 1.75  ## 行の送り。字の大きさに対する割合
const ROLE_GAP := 0.35  ## 制作の表示の、役と名前の間に足す行

var _data: EndingData
var _stage: EndingStage
var _clock: EndingClock
var _cover := ColorRect.new()
var _words := Control.new()
var _hint := SkipHint.new()
var _held_board := ColorRect.new()
var _held_bar := HintBar.new()
var _held: bool = false
var _away: bool = false  ## 窓から離れている
var _asked: bool = false  ## ポーズを押して止めている
var _leaving: float = 0.0  ## 終わりの暗転に掛ける秒。0 なら、まだ流れている
var _dark: float = 0.0
var _settle: int = SETTLE
var _inked: bool = false  ## 使う字を全部 1 度描いた
var _done: bool = false


func _init() -> void:
	super()
	pauses_game = false
	open_sound = &""
	close_sound = &""


## params: ending = EndingData、stage = 用意の済んだ EndingStage。
func open(params: Dictionary) -> void:
	super(params)
	_data = params["ending"]
	_stage = params["stage"]
	_clock = EndingClock.new(_data)
	_cover.color = Color.BLACK
	_held_board.color = Color(UiStyle.PANEL, HELD_SHADE)
	for board: ColorRect in [_cover, _held_board]:
		board.set_anchors_preset(Control.PRESET_FULL_RECT)
		board.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(board)
	move_child(_cover, 0)
	_held_board.hide()
	_words.draw.connect(_draw_words)
	put(_words, WORDS)
	put(_held_bar, Rect2(160, 964, 1600, 56))
	move_child(page, -1)
	_held_bar.set_hints([[&"pause", &"pause_resume"]])
	_held_bar.hide()
	_hint.hold_seconds = SKIP_HOLD
	_hint.skipped.connect(_leave.bind(SKIP_FADE, SKIP_FADE))
	add_child(_hint)
	ui.screen_changed.connect(func(_top: StringName) -> void: _sync_held())
	_show()
	_away = ui.is_away()
	_sync_held()


## 外から閉じられても、待っている Game を残さない。
func close() -> void:
	super()
	_finish()


func on_cancel() -> bool:
	return false


func get_time() -> float:
	return _clock.time


func get_clock() -> EndingClock:
	return _clock


func is_held() -> bool:
	return _held


## 確認用。その秒へ跳ぶ。
func seek(seconds: float) -> void:
	_clock.seek(seconds)
	_stage.rewind_to(seconds)
	_show()


func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_FOCUS_IN]:
		_away = what == NOTIFICATION_APPLICATION_FOCUS_OUT
		_sync_held()


func _input(event: InputEvent) -> void:
	if _leaving > 0.0 or ui.get_top() != UiRoot.ENDING:
		return
	if event.is_action_pressed(&"pause") or _asked and event.is_action_pressed(&"ui_accept"):
		get_viewport().set_input_as_handled()
		_asked = not _asked
		AudioManager.play_ui(&"ui_accept")
		_sync_held()


func _process(delta: float) -> void:
	super(delta)
	if _held or _done or _clock == null:
		return
	if _settle > 0:
		_settle -= 1
		return
	_clock.advance(delta)
	if _leaving > 0.0:
		_dark = minf(_dark + delta / _leaving, 1.0)
	elif _clock.time >= _data.ends:
		_leave(END_FADE, END_MUSIC)
	_show()
	if _dark >= 1.0:
		_finish()


func _show() -> void:
	_stage.show_at(_clock.time)
	_cover.color.a = maxf(_stage.get_shade(_clock.time), smoothstep(0.0, 1.0, _dark))
	_words.modulate.a = 1.0 - _dark
	_words.queue_redraw()


func _leave(fade: float, music_fade: float) -> void:
	if _leaving > 0.0:
		return
	_leaving = fade
	_hint.hide()
	_hint.process_mode = Node.PROCESS_MODE_DISABLED
	AudioManager.stop_music(music_fade)


func _finish() -> void:
	if not _done:
		_done = true
		AudioManager.set_music_paused(false)
		AudioManager.set_world_paused(false)
		finished.emit()


## 止める訳が 1 つでもあれば止め、全部無くなったら続ける。
func _sync_held() -> void:
	if _done or _clock == null:
		return
	var wanted := _asked or _away or ui.get_top() == UiRoot.DISCONNECTED
	if wanted == _held:
		return
	_held = wanted
	_held_board.visible = wanted
	_held_bar.visible = wanted and _asked
	_hint.process_mode = Node.PROCESS_MODE_DISABLED if wanted or _leaving > 0.0 else Node.PROCESS_MODE_INHERIT
	_stage.process_mode = Node.PROCESS_MODE_DISABLED if wanted else Node.PROCESS_MODE_INHERIT
	AudioManager.set_music_paused(wanted)
	AudioManager.set_world_paused(wanted)


# --- 言葉 ---

func _draw_words() -> void:
	if not _inked:
		_ink_all()
	for words: EndingData.Words in [_data.texts, _data.credits]:
		var since := _clock.time - words.at
		if since < 0.0 or _clock.time >= words.get_end():
			continue
		var index := mini(int(since / words.each), words.keys.size() - 1)
		var into := since - index * words.each
		var shown := smoothstep(0.0, APPEAR, into) * smoothstep(0.0, APPEAR, words.each - into)
		_draw_page(DataDB.get_text(words.keys[index]).split("\n"), _get_sizes(words, index), shown)


## 使う字を、見えない濃さで全部描いておく。始まりの暗い間に済ませ、言葉が替わる瞬間に、字の用意で止まらない。
func _ink_all() -> void:
	_inked = true
	for words: EndingData.Words in [_data.texts, _data.credits]:
		for index: int in words.keys.size():
			_draw_page(DataDB.get_text(words.keys[index]).split("\n"), _get_sizes(words, index), 0.004)


## 行ごとの字の大きさ。制作の表示の 1 枚目は題と副題、ほかの 2 行の物は役と名前。
func _get_sizes(words: EndingData.Words, index: int) -> Array[int]:
	if words == _data.texts:
		return [UiStyle.SIZE_ITEM]
	if index == 0:
		return [UiStyle.SIZE_BANNER, UiStyle.SIZE_BODY]
	if DataDB.get_text(words.keys[index]).contains("\n"):
		return [UiStyle.SIZE_NOTE, UiStyle.SIZE_ITEM]
	return [UiStyle.SIZE_ITEM]


## 枠の真ん中に、行を中央ぞろえで置く。
func _draw_page(lines: PackedStringArray, sizes: Array[int], shown: float) -> void:
	var heights := PackedFloat32Array()
	var total := 0.0
	for index: int in lines.size():
		var size_here := sizes[mini(index, sizes.size() - 1)]
		heights.append(UiStyle.get_size(size_here) * LINE + (UiStyle.get_size(size_here) * ROLE_GAP if sizes.size() > 1 and index > 0 else 0.0))
		total += heights[index]
	var y := (WORDS.size.y - total) * 0.5
	for index: int in lines.size():
		var role := sizes.size() > 1 and sizes[0] < sizes[1] and index == 0
		var color := UiStyle.TEXT_WEAK if role else UiStyle.TEXT
		UiStyle.draw_text(_words, lines[index], Vector2(WORDS.size.x * 0.5, y + heights[index] * 0.5),
				sizes[mini(index, sizes.size() - 1)], Color(color, shown), HORIZONTAL_ALIGNMENT_CENTER)
		y += heights[index]
