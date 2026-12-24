class_name PauseScreen
extends UiScreen
## ポーズ（docs/design/ui.md 6.3）。時間を止めるのは UiRoot と Game。
# STUB: UI-5 … 今は「遊びに戻る」「設定」「タイトルへ戻る」だけ。札と中身に替える。

const FIRST := Rect2(160, 208, 760, UiItem.ROW)


func open(params: Dictionary) -> void:
	super(params)
	add_backing()
	add_heading(DataDB.get_region(Game.get_loader().get_current().region_id).name)
	put(UiRope.new(), Rect2(118, 176, 24, 744))
	var resume := UiItem.new(DataDB.get_text(&"pause_resume"))
	resume.accepted.connect(ui.close_top)
	put(resume, FIRST)
	var settings := UiItem.new(DataDB.get_text(&"title_settings"))
	settings.accepted.connect(func() -> void: ui.open_screen(&"settings"))
	put(settings, Rect2(FIRST.position + Vector2(0, UiItem.ROW), FIRST.size))
	var leave := UiItem.new(DataDB.get_text(&"pause_to_title"))
	leave.accepted.connect(_on_leave)
	put(leave, Rect2(FIRST.position + Vector2(0, UiItem.ROW * 2.0), FIRST.size))
	var bar := put(HintBar.new(), Rect2(160, 964, 1600, 56)) as HintBar
	bar.set_hints([[&"ui_accept", &"hint_accept"], [&"ui_cancel", &"hint_back"]])


func _on_leave() -> void:
	if await ui.ask(&"confirm_title"):
		Game.return_to_title()
