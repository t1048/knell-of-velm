class_name ForgeScreen
extends UiScreen
## 武器を打ち直す（docs/design/ui.md 6.9）。params は要らない。操作を止めるのは呼ぶ側（Npc）。
## 決めた瞬間に、鐘片と残響が減って段階が上がる（GameState の中で 1 度に済む）。槌の音の 0.9 秒は見せ方だけなので、
## 途中で閉じても、払っただけにはならない。

const FIRST := Vector2(160, 208)
const WIDE := 760.0
const DETAIL := Rect2(984, 208, 776, 640)
const BLOWS: Array[float] = [0.0, 0.3, 0.6]  ## 音 ui_forge の槌の時刻 秒
const WORK := 0.9  ## 刻みが増えるまで。音の澄んだ 1 音と合わせる
const REST := 0.35  ## 刻みが増えてから、次の決定を受けない秒
const SETTLE := 1.6  ## 打った武器の、前と後を見せる秒。次の段階の見込みはその後
const BLOW_RUMBLE := Vector3(0.0, 0.45, 0.07)  ## 弱い側、強い側、秒
const DONE_RUMBLE := Vector3(0.35, 0.15, 0.25)

var _rows: Array[ForgeRow] = []
var _detail := TradeDetail.new()
var _echoes := HudEchoes.new()
var _bar := HintBar.new()
var _struck: ForgeRow  ## 今打っているか、打ち終えたばかりの武器
var _lines: Array[TradeDetail.Line] = []  ## その前と後
var _forged: Array[StringName] = []  ## この画面で打ち直した武器
var _time: float = 0.0  ## 打ち始めてからの秒


func _init() -> void:
	super()
	pauses_game = false


func open(params: Dictionary) -> void:
	super(params)
	add_backing()
	add_heading(DataDB.get_text(&"forge_title"))
	put(_echoes, HudEchoes.RECT)
	_echoes.set_total(GameState.get_echoes())
	Events.echoes_changed.connect(func(total: int, delta: int) -> void: _echoes.change(total, delta, false))
	put(UiRope.new(), Rect2(118, 192, 24, 480))
	for id: StringName in GameState.get_owned_weapons():
		var row := ForgeRow.new(id, DataDB.get_weapon(id).name)
		row.level = GameState.get_weapon_level(id)
		row.accepted.connect(_strike.bind(row))
		put(row, Rect2(FIRST + Vector2(0.0, ForgeRow.TALL * _rows.size()), Vector2(WIDE, ForgeRow.TALL)))
		_rows.append(row)
	put(_detail, DETAIL)
	put(_bar, Rect2(160, 964, 1600, 56))
	selection_changed.connect(func(_item: UiItem) -> void: _refresh())


## 手にしている武器を打ち直していれば、閉じた時に刃が光る。
func close() -> void:
	super()
	if _forged.has(GameState.get_current_weapon()):
		Fx.feel.play_forged()


func get_first_focus() -> Control:
	return _rows[maxi(GameState.get_owned_weapons().find(GameState.get_current_weapon()), 0)]


func _process(delta: float) -> void:
	super(delta)
	_echoes.advance(delta)
	_echoes.fade(1.0, false, delta)
	if _struck == null or _closing:
		return
	var before := _time
	_time += delta
	for blow: float in BLOWS:
		if before < blow and _time >= blow:
			_blow()
	if before < WORK and _time >= WORK:
		_finish()
	elif _time >= WORK + SETTLE:
		_struck = null
		_refresh()


# --- 中身 ---

func _refresh() -> void:
	var row := get_selected() as ForgeRow
	if row == null:
		return
	_detail.show_item(row.id, DataDB.get_weapon(row.id).name, DataDB.get_text("trait_" + row.id))
	if row == _struck:
		_detail.show_lines(_lines, [], _time >= WORK)
	else:
		_detail.show_lines(_get_lines(row.id), _get_warns(row.id))
	var hints: Array[Array] = []
	if not GameState.get_upgrade_cost(row.id).is_empty() or row == _struck:
		hints.append([&"ui_accept", &"hint_forge"])
	hints.append([&"ui_cancel", &"hint_back"])
	_bar.set_hints(hints)


## 前 → 後。足りない物は、今の数だけ。もう打てない武器は、攻撃力と段階だけ。
func _get_lines(id: StringName) -> Array[TradeDetail.Line]:
	var cost := GameState.get_upgrade_cost(id)
	var level := GameState.get_weapon_level(id)
	var power := LevelValues.format(GameState.get_attack_power(id))
	if cost.is_empty():
		return [TradeDetail.Line.new(&"value_attack", power), TradeDetail.Line.new(&"value_upgrade", "+%d" % level)]
	return [
		TradeDetail.Line.new(&"value_attack", power, LevelValues.format(GameState.get_attack_power(id, 1)), true),
		TradeDetail.Line.new(&"value_upgrade", "+%d" % level, "+%d" % (level + 1), true),
		TradeDetail.Line.new(&"cost_shards", str(cost[&"shards"])),
		_make_have(&"have_shards", GameState.get_item_count(GameState.SHARD), cost[&"shards"]),
		TradeDetail.Line.new(&"cost_need", UiStyle.format_number(cost[&"echoes"])),
		_make_have(&"cost_have", GameState.get_echoes(), cost[&"echoes"]),
	]


func _make_have(key: StringName, have: int, need: int) -> TradeDetail.Line:
	return TradeDetail.Line.new(key, UiStyle.format_number(have), UiStyle.format_number(have - need) if have >= need else "")


func _get_warns(id: StringName) -> Array[Array]:
	var cost := GameState.get_upgrade_cost(id)
	if cost.is_empty():
		return [TradeDetail.make_warn(&"forge_full")]
	var warns: Array[Array] = []
	var shards: int = cost[&"shards"] - GameState.get_item_count(GameState.SHARD)
	var echoes: int = cost[&"echoes"] - GameState.get_echoes()
	if shards > 0:
		warns.append(TradeDetail.make_warn(&"short_shards", shards))
	if echoes > 0:
		warns.append(TradeDetail.make_warn(&"short_echoes", echoes))
	return warns


# --- 打ち直す ---

func _strike(row: ForgeRow) -> void:
	if _closing or _struck != null and _time < WORK + REST:
		return
	var lines := _get_lines(row.id)
	if not GameState.upgrade_weapon(row.id):
		_struck = null
		_refresh()
		AudioManager.play_ui(&"ui_denied")
		_detail.deny()
		return
	SaveManager.request_autosave()
	AudioManager.play_ui(&"ui_forge")
	_forged.append(row.id)
	_struck = row
	_lines = lines
	_time = 0.0
	_blow()
	_refresh()


## 槌の 1 打。
func _blow() -> void:
	_struck.ring()
	InputDevice.vibrate(BLOW_RUMBLE.x, BLOW_RUMBLE.y, BLOW_RUMBLE.z)


## 刻みが 1 つ増える。
func _finish() -> void:
	_struck.level = GameState.get_weapon_level(_struck.id)
	_struck.flash()
	InputDevice.vibrate(DONE_RUMBLE.x, DONE_RUMBLE.y, DONE_RUMBLE.z)
	_refresh()
	if get_selected() == _struck:
		_detail.flash()
