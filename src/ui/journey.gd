class_name Journey
extends RefCounted
## 旅を始める・続ける。タイトルと旅を選ぶ画面の、どちらからも同じ道を通る。
# STUB: GAM-1 … Game.new_game・Game.continue_game ができたら、中身をその呼び出しに替える。

const FADE_SECONDS := 0.8
const FALLBACK := &"test_room"  ## 区域のシーンがまだ無い間、代わりに開く部屋
const FALLBACK_SPOT := &"start"


## 新しい旅。枠にあった物は消える。最初の記録が書けなくても始まり、SaveManager が後で書き直す。
static func start(ui: UiRoot, slot: int) -> void:
	SaveManager.start_slot(slot)
	await _leave(ui)


## 読めなければ false。画面はそのまま。
static func resume(ui: UiRoot, slot: int) -> bool:
	if not SaveManager.load_slot(slot):
		return false
	_leave(ui)
	return true


## 暗くなってから画面を閉じ、区域へ入る。fade_out を呼んだ瞬間から操作を受けないので、二重には始まらない。
static func _leave(ui: UiRoot) -> void:
	await ui.fade_out(FADE_SECONDS)
	ui.close_all()
	var region := GameState.get_resume_region()
	var spot := GameState.get_last_bell()
	if spot == &"":
		spot = DataDB.get_region(region).start_marker
	if not ResourceLoader.exists(DataDB.get_region(region).scene):
		region = FALLBACK
		spot = FALLBACK_SPOT
	Game.go_to(region, spot)
