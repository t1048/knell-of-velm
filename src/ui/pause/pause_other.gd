class_name PauseOther
extends PausePage
## そのほかの札。設定、操作の一覧（選ぶと右に出る）、タイトルへ戻る、遊びに戻る。

const SETTINGS := &"title_settings"
const CONTROLS := &"pause_controls"
const TO_TITLE := &"pause_to_title"
const RESUME := &"pause_resume"
const ABOUT: Dictionary[StringName, StringName] = {
	SETTINGS: &"pause_settings_desc", TO_TITLE: &"pause_to_title_desc", RESUME: &"pause_resume_desc",
}
## 操作の一覧の 15 行（story.md 8.10）。名前の文言は act_<アクション>。
const ACTIONS: Array[StringName] = [
	&"move", &"look", &"attack_light", &"attack_heavy", &"guard", &"parry", &"dodge", &"lock_on", &"lock_switch", &"interact",
	&"heal", &"bell_art", &"art_next", &"weapon_switch", &"pause",
]
const ROW := 47.0
const GLYPH := 40.0
const NAME_X := 236.0  ## 絵の左の端から名前まで

var _about := Label.new()
var _controls := Control.new()


func _ready() -> void:
	for part: Control in [_about, _controls]:
		add_child(part)
		part.position = RIGHT.position
		part.size = RIGHT.size
		part.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_controls.visible = false
	_controls.draw.connect(_draw_controls)
	for index: int in ACTIONS.size():
		var icon := GlyphIcon.new()
		icon.action = ACTIONS[index]
		icon.glyph_height = GLYPH
		icon.align = 0.0
		icon.position = Vector2(0.0, ROW * index + (ROW - GLYPH) * 0.5)
		_controls.add_child(icon)


func get_ids() -> Array[StringName]:
	return [SETTINGS, CONTROLS, TO_TITLE, RESUME]


func fill(row: PauseRow) -> void:
	row.text = DataDB.get_text(row.id)


func show_item(id: StringName) -> void:
	_controls.visible = id == CONTROLS
	_about.text = DataDB.get_text(ABOUT[id]).format({"place": Game.get_resume_name()}) if ABOUT.has(id) else ""


func get_action(id: StringName) -> StringName:
	return &"" if id == CONTROLS else &"hint_accept"


func use(id: StringName) -> void:
	match id:
		SETTINGS:
			ui.open_screen(&"settings")
		RESUME:
			ui.close_top()
		TO_TITLE:
			if await ui.ask(&"confirm_title", {"place": Game.get_resume_name()}):
				Game.return_to_title()


func _draw_controls() -> void:
	for index: int in ACTIONS.size():
		UiStyle.draw_text(_controls, DataDB.get_text("act_" + ACTIONS[index]), Vector2(NAME_X, ROW * (index + 0.5)), UiStyle.SIZE_BODY, UiStyle.TEXT)
