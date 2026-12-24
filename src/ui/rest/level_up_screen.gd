class_name LevelUpScreen
extends UiScreen
## 能力を高める（docs/design/ui.md 6.6）。灯鐘のメニューと、エダとの会話の後から開く。params は要らない。
## 右で足し、左で戻す。何段でもまとめて選べて、「これで決める」→ 確認の板で初めて残響が減る。
## 灯鐘の外から開くとき（操作を止めるのは呼ぶ側）:
##   Game.set_scripted(true)
##   await (Game.get_ui().open_screen(&"level_up") as LevelUpScreen).finished
##   Game.set_scripted(false)

signal finished  ## 閉じた。上げたかどうかは問わない

const STATS: Array[Defs.Stat] = [Defs.Stat.VITALITY, Defs.Stat.ENDURANCE, Defs.Stat.STRENGTH, Defs.Stat.RESONANCE]
const FIRST := Vector2(160, 160)
const ROW := Vector2(760, 108)
const COST := Rect2(160, 612, 760, 192)
const DECIDE := Rect2(160, 828, 760, UiItem.ROW)
const VALUES := Rect2(984, 160, 776, 640)
const REST := 0.35  ## 決めた後、次の決定を受けない秒
const SETTLE := 0.9  ## 決めた後、上がった値だけを見せる秒。次の見込みはその後
const RUMBLE := Vector3(0.25, 0.45, 0.22)  ## 決めた時の振動。弱い側、強い側、秒

static var _last: int = 0  ## 前に上げた能力の行

var _rows: Array[StatRow] = []
var _steps: Dictionary[Defs.Stat, int] = {}
var _cost := LevelCost.new()
var _values := LevelValues.new()
var _decide := UiItem.new(DataDB.get_text(&"level_decide"))
var _bar := HintBar.new()
var _rest: float = 0.0
var _settle: float = 0.0
var _raised: bool = false  ## 1 つでも上げた。閉じた時に、体に効果を出す


func _init() -> void:
	super()
	pauses_game = false


func open(params: Dictionary) -> void:
	super(params)
	add_backing()
	add_heading(DataDB.get_text(&"rest_level"))
	put(UiRope.new(), Rect2(118, FIRST.y, 24, DECIDE.end.y - FIRST.y))
	for index: int in STATS.size():
		var row := StatRow.new(STATS[index])
		row.accepted.connect(_change.bind(index, 1))
		_rows.append(row)
		put(row, Rect2(FIRST + Vector2(0, ROW.y * index), ROW))
	put(_cost, COST)
	put(_decide, DECIDE)
	put(_values, VALUES)
	put(_bar, Rect2(160, 964, 1600, 56))
	_decide.accepted.connect(_ask)
	selection_changed.connect(func(_item: UiItem) -> void: _refresh())
	_refresh()


func close() -> void:
	super()
	if _raised:
		Fx.feel.play_level_up()
	finished.emit()


func get_first_focus() -> Control:
	return _rows[_last]


func accept() -> void:
	if _rest <= 0.0:
		super()


func on_move(step: Vector2i, held: float) -> void:
	var row := get_selected() as StatRow
	if step.x == 0:
		super(step, held)
	elif row != null:
		_change(_rows.find(row), step.x)


## どの行からでも決められる。
func on_detail() -> void:
	if _count() > 0 and _rest <= 0.0:
		_ask()


## 選んだ分があれば、まずそれを取り消す。もう一度で閉じる。
func on_cancel() -> bool:
	if _count() == 0:
		return true
	AudioManager.play_ui(&"ui_cancel")
	_steps.clear()
	_refresh()
	return false


func _process(delta: float) -> void:
	super(delta)
	_rest = maxf(_rest - delta, 0.0)
	if _settle > 0.0:
		_settle -= delta
		if _settle <= 0.0:
			_refresh()


# --- 選ぶ ---

func _change(index: int, way: int) -> void:
	var stat := STATS[index]
	if way > 0 and not _can_raise(stat):
		AudioManager.play_ui(&"ui_denied")
		if not _is_full(stat):
			_cost.deny()
		return
	if way < 0 and _steps.get(stat, 0) == 0:
		return
	_steps[stat] = _steps.get(stat, 0) + way
	AudioManager.play_ui(&"ui_slide")
	_refresh()


func _count() -> int:
	return _steps.values().reduce(func(sum: int, each: int) -> int: return sum + each, 0)


## 選んだ分の全部に要る残響。
func _get_spent() -> int:
	var spent := 0
	for step: int in _count():
		spent += DataDB.get_growth().get_level_cost(GameState.get_level() + step)
	return spent


func _get_next_cost() -> int:
	return DataDB.get_growth().get_level_cost(GameState.get_level() + _count())


func _is_full(stat: Defs.Stat) -> bool:
	return GameState.get_stat(stat) + _steps.get(stat, 0) >= DataDB.get_growth().stat_max


func _can_raise(stat: Defs.Stat) -> bool:
	return not _is_full(stat) and _get_spent() + _get_next_cost() <= GameState.get_echoes()


func _refresh() -> void:
	var count := _count()
	for row: StatRow in _rows:
		row.show_plan(_steps.get(row.stat, 0), _can_raise(row.stat))
	_cost.show_cost(GameState.get_level(), count, _get_spent(), GameState.get_echoes(),
			0 if STATS.all(_is_full) else _get_next_cost())
	# まだ選んでいなければ、今の行を 1 上げたときの見込みを見せる
	var ahead := _steps
	var row := get_selected() as StatRow
	if count == 0 and row != null and _settle <= 0.0:
		ahead = {row.stat: 1}
	_values.show_values(GameState.get_derived(), GameState.preview_derived(ahead), count > 0)
	_decide.reason = "" if count > 0 else DataDB.get_text(&"level_none")
	var hints: Array[Array] = []
	if row != null:
		hints = [[&"ui_side", &"hint_change"], [&"ui_accept", &"hint_raise"]]
		if count > 0:
			hints.append([&"ui_detail", &"hint_decide"])
	else:
		hints = [[&"ui_accept", &"hint_decide"]]
	hints.append([&"ui_cancel", &"hint_undo" if count > 0 else &"hint_back"])
	_bar.set_hints(hints)


# --- 決める ---

func _ask() -> void:
	var level := GameState.get_level()
	var values := {"from": level, "to": level + _count(), "n": UiStyle.format_number(_get_spent())}
	if await ui.ask(&"confirm_level", values) and is_inside_tree() and not _closing:
		_raise()


func _raise() -> void:
	var before := GameState.get_derived()
	var raised: Array[StatRow] = []
	for index: int in STATS.size():
		for step: int in _steps.get(STATS[index], 0):
			if GameState.level_up(STATS[index]) and not raised.has(_rows[index]):
				raised.append(_rows[index])
				_last = index
	_steps.clear()
	if raised.is_empty():
		_refresh()
		return
	_raised = true
	_renew_player()
	SaveManager.request_autosave()
	_rest = REST
	_settle = SETTLE
	AudioManager.play_ui(&"ui_level_up")
	InputDevice.vibrate(RUMBLE.x, RUMBLE.y, RUMBLE.z)
	var after := GameState.get_derived()
	var changed: Array[StringName] = []
	changed.assign(after.keys().filter(func(key: StringName) -> bool: return after[key] != before[key]))
	if not get_selected() is StatRow:  # 「これで決める」は、もう押せない
		select(raised[0], true)
	_refresh()
	_values.flash(changed)
	for row: StatRow in raised:
		row.flash()


## 新しい最大値を体に写す。体力が満ちていたなら、増えた分も満たす（休んだ直後に減って見えないように）。
func _renew_player() -> void:
	var player := Game.get_player()
	if player == null:
		return
	var health := player.get_node(^"Health") as Health
	var was_full := health.get_current() >= health.get_maximum()
	player.refresh_from_state()
	if was_full:
		health.setup(health.get_maximum())
