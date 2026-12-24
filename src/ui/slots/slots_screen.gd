class_name SlotsScreen
extends UiScreen
## 旅を選ぶ（docs/design/ui.md 6.2）。3 つの枠から、続ける・始める・消す。
## params の replace が true なら、空の枠が無いまま「新しい旅」を選んだとき。遊べる枠での決定は「消す」になる。

const FIRST := Vector2(160, 200)
const STEP := 240.0

var _cards: Array[SlotCard] = []
var _bar := HintBar.new()
var _replace: bool = false


func _init() -> void:
	super()
	pauses_game = false


func open(params: Dictionary) -> void:
	super(params)
	_replace = params.get("replace", false)
	add_backing()
	add_heading(DataDB.get_text(&"slots_title"))
	put(UiRope.new(), Rect2(118, 176, 24, 744))
	for slot: int in range(1, SaveManager.SLOTS + 1):
		var card := SlotCard.new(slot)
		card.refresh()
		card.accepted.connect(_on_accepted.bind(card))
		_cards.append(card)
		put(card, Rect2(FIRST + Vector2(0, STEP * (slot - 1)), SlotCard.CARD))
	put(_bar, Rect2(160, 964, 1600, 56))
	selection_changed.connect(func(_item: UiItem) -> void: _show_hints())


## 最後に遊んだ枠。
func get_first_focus() -> Control:
	return _cards[maxi(SaveManager.get_latest_slot() - 1, 0)]


func on_detail() -> void:
	var card := get_selected() as SlotCard
	if card != null and card.get_state() != "empty":
		_delete(card)


func _show_hints() -> void:
	var state := (get_selected() as SlotCard).get_state()
	var hints: Array[Array] = [[&"ui_accept", &"hint_accept"]]
	if state == "ok" and _replace:
		hints.clear()
	if state != "empty":
		hints.append([&"ui_detail", &"hint_delete"])
	hints.append([&"ui_cancel", &"hint_back"])
	_bar.set_hints(hints)


func _on_accepted(card: SlotCard) -> void:
	match card.get_state():
		"empty":
			Game.new_game(card.slot)
		"ok":
			if _replace:
				_delete(card)
				return
			Game.continue_game(card.slot)
			if SaveManager.get_active_slot() != card.slot:  # 開いている間に壊れた
				card.refresh()
				_show_hints()
		"broken":
			if await ui.ask(&"confirm_broken"):
				Game.new_game(card.slot)
		_:
			if await ui.ask(&"confirm_newer"):
				Game.new_game(card.slot)


func _delete(card: SlotCard) -> void:
	if not await ui.ask(&"confirm_delete"):
		return
	SaveManager.delete_slot(card.slot)
	card.refresh()
	card.ring()
	_show_hints()
