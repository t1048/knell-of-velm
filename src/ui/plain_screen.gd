class_name PlainScreen
extends UiScreen
## まだ作っていない画面の代わり。見出しと「戻る」だけで、行き止まりにしない。
# STUB: UI-4〜7・END-1 … 全部の画面ができたら、このファイルを消す。

const TITLES: Dictionary[StringName, StringName] = {
	&"settings": &"title_settings", &"rest": &"rest_level", &"level_up": &"rest_level", &"travel": &"rest_travel",
	&"shop": &"shop_title", &"forge": &"forge_title",
}


func open(params: Dictionary) -> void:
	super(params)
	add_backing()
	if TITLES.has(name):
		add_heading(DataDB.get_text(TITLES[name]))
	put(UiRope.new(), Rect2(118, 176, 24, 744))
	put(UiItem.new(DataDB.get_text(&"pause_empty")), Rect2(160, 208, 760, UiItem.ROW))
	var bar := put(HintBar.new(), Rect2(160, 964, 1600, 56)) as HintBar
	bar.set_hints([[&"ui_cancel", &"hint_back"]])
