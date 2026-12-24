extends Node
## data/ の JSON を起動時に全部読み、型付きの値で返す（architecture.md 9 章）。data/ を読むのはここだけ。
## 誤りはファイル名とキー名つきの push_error で知らせ、直せない所は既定値のまま続ける（落ちない）。
## まだ作られていないファイル（後の担当の moves・区域のシーン・道具など）は誤りにせず、debug のログに並べる。
## 行の足し方とファイルの形は data/README.md。

const MOVES_DIR := "res://data/moves"
const PLAYER := &"player"
const SHIELD := &"keeper_shield"
const FORMAT := 1
const CLIP_KEYS: Array[String] = ["length", "loop", "speed", "events"]
const SWAY_NAMES: Array[String] = ["root", "end"]
const SWAY_NUMBERS: Array[String] = ["stiffness", "drag", "gravity", "radius"]
const SHOP_KEYS: Array[String] = ["item", "price", "stock"]
const DIALOGUE_KINDS: Array[String] = ["lead", "first", "stage", "aside", "repeat"]
const DIALOGUE_LISTS: Array[String] = ["places", "needs", "unless", "repeats", "lines"]

var _player := PlayerTuning.new()
var _interactions: Dictionary[StringName, InteractData] = {}
var _camera := CameraTuning.new()
var _growth := GrowthData.new()
var _feels: Dictionary[StringName, FeelData] = {}
var _weapons: Dictionary[StringName, WeaponData] = {}
var _shields: Dictionary[StringName, ShieldData] = {}
var _arts: Dictionary[StringName, BellArtData] = {}
var _enemies: Dictionary[StringName, EnemyData] = {}
var _enemy_tuning := EnemyTuning.new()
var _bosses: Dictionary[StringName, BossData] = {}
var _npcs: Dictionary[StringName, NpcData] = {}
var _regions: Dictionary[StringName, RegionData] = {}
var _endings: Dictionary[StringName, EndingData] = {}
var _items: Dictionary[StringName, ItemData] = {}
var _shop: Array[Dictionary] = []
var _texts: Dictionary[StringName, String] = {}
var _dialogues: Dictionary[StringName, Dictionary] = {}
var _clips: Dictionary[StringName, Dictionary] = {}  ## キャラクター → 名前 → {"length","loop","speed","events"}
var _moves: Dictionary[StringName, Dictionary] = {}  ## キャラクター → 技 ID → MoveData
var _sways: Dictionary[StringName, Array] = {}
var _pending: Array[String] = []  ## まだ無いファイル
var _reported: Dictionary[String, bool] = {}


## 読み込みの間に出た誤りを数える。型の from_dict が出す push_error も含めるため、ログの側で数える。
class ErrorCounter extends Logger:
	var count := 0

	func _log_error(_function: String, _file: String, _line: int, _code: String, _rationale: String,
			_editor_notify: bool, error_type: int, _backtraces: Array[ScriptBacktrace]) -> void:
		if error_type != ERROR_TYPE_WARNING:
			count += 1


func _ready() -> void:
	var counter := ErrorCounter.new()
	OS.add_logger(counter)
	_load_all()
	_check_references()
	OS.remove_logger(counter)
	if OS.is_debug_build():
		_print_summary(counter.count)


## 無ければ null。
func get_move(character: StringName, move_id: StringName) -> MoveData:
	var move: MoveData = _moves.get(character, {}).get(move_id)
	if move == null:
		_missing("技", "%s/%s" % [character, move_id])
	return move


## 名前 → {"length","loop","speed","events"}。speed は移動のクリップだけにある。
## events は {"time","name","value"} の並び。無ければ空。
func get_clips(character: StringName) -> Dictionary:
	if not _clips.has(character):
		_missing("クリップ", character)
	return _clips.get(character, {})


## 揺れ骨の列の並び（architecture.md 12.1）。書いていなければ空。
func get_sway(character: StringName) -> Array:
	return _sways.get(character, [])


func get_player() -> PlayerTuning:
	return _player


## 物の使い方 1 種類（data/player.json の interactions）。
func get_interaction(id: StringName) -> InteractData:
	if not _interactions.has(id):
		_missing("物の使い方", id)
		return InteractData.new()
	return _interactions[id]


func get_camera() -> CameraTuning:
	return _camera


## 手応えの種類 1 つ（data/feel.json）。
func get_feel(id: StringName) -> FeelData:
	if not _feels.has(id):
		_missing("手応え", id)
		return FeelData.new()
	return _feels[id]


func get_weapon(id: StringName) -> WeaponData:
	if not _weapons.has(id):
		_missing("武器", id)
		return WeaponData.new()
	return _weapons[id]


func get_shield() -> ShieldData:
	if not _shields.has(SHIELD):
		_missing("盾", SHIELD)
		return ShieldData.new()
	return _shields[SHIELD]


func get_art(id: StringName) -> BellArtData:
	if not _arts.has(id):
		_missing("鐘技", id)
		return BellArtData.new()
	return _arts[id]


func get_enemy(id: StringName) -> EnemyData:
	if not _enemies.has(id):
		_missing("敵", id)
		return EnemyData.new()
	return _enemies[id]


## 全部の敵に共通の値（data/enemies.json の common）。
func get_enemy_tuning() -> EnemyTuning:
	return _enemy_tuning


func get_boss(id: StringName) -> BossData:
	if not _bosses.has(id):
		_missing("ボス", id)
		return BossData.new()
	return _bosses[id]


## 話せる人（data/npcs.json）。
func get_npc(id: StringName) -> NpcData:
	if not _npcs.has(id):
		_missing("話せる人", id)
		return NpcData.new()
	return _npcs[id]


func get_region(id: StringName) -> RegionData:
	if not _regions.has(id):
		_missing("区域", id)
		return RegionData.new()
	return _regions[id]


## 結末の秒の表（data/endings.json）。無ければ null。
func get_ending(id: StringName) -> EndingData:
	if not _endings.has(id):
		_missing("結末", id)
	return _endings.get(id)


func get_item(id: StringName) -> ItemData:
	if not _items.has(id):
		_missing("道具", id)
		return ItemData.new()
	return _items[id]


func get_growth() -> GrowthData:
	return _growth


## 表にある ID の全部。kind は &"weapon"・&"art"・&"region"・&"item"・&"dialogue"・&"npc"。並びはファイルの順。
func get_ids(kind: StringName) -> Array[StringName]:
	var tables: Dictionary[StringName, Dictionary] = {
		&"weapon": _weapons, &"art": _arts, &"region": _regions, &"item": _items, &"dialogue": _dialogues, &"npc": _npcs,
	}
	var ids: Array[StringName] = []
	ids.assign(tables[kind].keys())
	return ids


## 並びが画面の順。{"item","price","stock"}。
func get_shop() -> Array[Dictionary]:
	return _shop


## ui.json・notes.json・ending.json の文。無ければキーをそのまま返す。
func get_text(key: StringName) -> String:
	if not _texts.has(key):
		_missing("文言", key)
	return _texts.get(key, String(key))


func get_dialogue(id: StringName) -> Dictionary:
	if not _dialogues.has(id):
		_missing("会話", id)
	return _dialogues.get(id, {})


## 同じ物は 1 回だけ知らせる（毎フレーム呼ばれてもログを埋めない）。
func _missing(kind: String, id: String) -> void:
	var key := "%s %s" % [kind, id]
	if not _reported.has(key):
		_reported[key] = true
		push_error("DataDB: 無いデータ: " + key)


# --- 読み込み ---

func _load_all() -> void:
	# 読めなかったファイルは、ここで既定値のままにする（欠けたキーを全部並べない）。
	var player_file := _read_file("data/player.json", ["player", "interactions"])
	var player := _table(player_file, "data/player.json", "player")
	if not player.is_empty():
		_player = PlayerTuning.from_dict(_label("player", "data/player.json"), player)
		_player.id = PLAYER
	_fill(_interactions, "data/player.json", _table(player_file, "data/player.json", "interactions"), InteractData.from_dict)
	var camera := _read_table("data/camera.json", "camera")
	if not camera.is_empty():
		_camera = CameraTuning.from_dict(_label("camera", "data/camera.json"), camera)
		_camera.id = &"camera"
	var growth := _read_table("data/growth.json", "growth")
	if not growth.is_empty():
		_growth = GrowthData.from_dict(_label("growth", "data/growth.json"), growth)
		_growth.id = &"growth"
	_fill(_feels, "data/feel.json", _read_table("data/feel.json", "feel"), FeelData.from_dict)
	var weapon_file := _read_file("data/weapons.json", ["weapons", "shields"])
	_fill(_weapons, "data/weapons.json", _table(weapon_file, "data/weapons.json", "weapons"), WeaponData.from_dict)
	_fill(_shields, "data/weapons.json", _table(weapon_file, "data/weapons.json", "shields"), ShieldData.from_dict)
	_fill(_arts, "data/bell_arts.json", _read_table("data/bell_arts.json", "arts"), BellArtData.from_dict)
	var enemy_file := _read_file("data/enemies.json", ["common", "enemies"])
	var common := _table(enemy_file, "data/enemies.json", "common")
	if not common.is_empty():
		_enemy_tuning = EnemyTuning.from_dict(_label("common", "data/enemies.json"), common)
	_fill(_enemies, "data/enemies.json", _table(enemy_file, "data/enemies.json", "enemies"), EnemyData.from_dict)
	_fill(_bosses, "data/bosses.json", _read_table("data/bosses.json", "bosses"), BossData.from_dict)
	for id: StringName in _bosses:
		for index: int in _bosses[id].phases.size():
			_bosses[id].phases[index].id = StringName("%s#%d" % [id, index + 1])
	_fill(_regions, "data/regions.json", _read_table("data/regions.json", "regions"), RegionData.from_dict)
	_fill(_npcs, "data/npcs.json", _read_table("data/npcs.json", "npcs"), NpcData.from_dict)
	_fill(_endings, "data/endings.json", _read_table("data/endings.json", "endings"), EndingData.from_dict)
	_load_moves()
	# ここから下は、作る担当がまだ先にいるファイル。無くても誤りにしない。
	_fill(_items, "data/items.json", _read_table("data/items.json", "items", false), ItemData.from_dict)
	_load_shop("data/shop.json")
	_load_texts("data/text/ui.json", "text")
	_load_texts("data/text/notes.json", "notes")
	_load_texts("data/text/ending.json", "text")
	_load_dialogues("data/text/dialogue.json")


## 型の from_dict が出す文面にファイル名も入れるための、読み込みの間だけの ID。
func _label(id: String, path: String) -> StringName:
	return StringName("%s（%s）" % [id, path])


func _fill(into: Dictionary, path: String, rows: Dictionary, build: Callable) -> void:
	for id: String in rows:
		if rows[id] is Dictionary:
			var row: DataRow = build.call(_label(id, path), rows[id])
			row.id = StringName(id)
			into[row.id] = row
		else:
			_error(path, id, "{ } の形でない")


func _read_table(path: String, key: String, required: bool = true) -> Dictionary:
	return _table(_read_file(path, [key], [], required), path, key)


func _table(root: Dictionary, path: String, key: String) -> Dictionary:
	if not root.has(key):
		return {}  # _read_file が知らせている
	if not root[key] is Dictionary:
		_error(path, key, "{ } の形でない")
		return {}
	return root[key]


## 一番外側の { } を読む。読めなければ空。keys は必須のキー、optional はあってもよいキー。
func _read_file(path: String, keys: Array[String], optional: Array[String] = [], required: bool = true) -> Dictionary:
	var full := "res://" + path
	if not FileAccess.file_exists(full):
		if required:
			_error(path, "", "ファイルがない")
		else:
			_pending.append(path)
		return {}
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(full)) != OK:
		_error(path, "", "JSON として読めない（%d 行目の近く）: %s" % [json.get_error_line() + 1, json.get_error_message()])
		return {}
	if not json.data is Dictionary:
		_error(path, "", "一番外側が { } でない")
		return {}
	var root: Dictionary = json.data
	if not _is_number(root.get("format")) or int(root["format"]) != FORMAT:
		_error(path, "format", "%d でない: %s" % [FORMAT, root.get("format")])
	for key: String in keys:
		if not root.has(key):
			_error(path, key, "必須のキーがない")
	for key: String in root:
		if key != "format" and not keys.has(key) and not optional.has(key):
			_error(path, key, "知らないキー")
	return root


func _load_moves() -> void:
	for file: String in DirAccess.get_files_at(MOVES_DIR):
		if file.get_extension() != "json":
			continue
		var path := "data/moves/" + file
		var character := StringName(file.get_basename())
		var root := _read_file(path, ["character", "clips"], ["moves", "sway"])
		if character != PLAYER and not _enemies.has(character) and not _bosses.has(character) and not _npcs.has(character):
			_error(path, "", "このファイル名の敵・ボス・NPC がいない")
		if root.has("character") and str(root["character"]) != String(character):
			_error(path, "character", "ファイル名と違う: %s" % root["character"])
		_clips[character] = _read_clips(path, _table(root, path, "clips"))
		var moves := {}
		var rows := _table(root, path, "moves")
		for id: String in rows:
			if rows[id] is Dictionary:
				var move := MoveData.from_dict(_label(id, path), rows[id])
				move.id = StringName(id)
				moves[move.id] = move
			else:
				_error(path, "moves." + id, "{ } の形でない")
		_moves[character] = moves
		_sways[character] = _read_sway(path, root.get("sway", []))
		_check_moves(path, character)


func _read_clips(path: String, rows: Dictionary) -> Dictionary:
	var clips := {}
	for id: String in rows:
		var where := "clips." + id
		if not rows[id] is Dictionary:
			_error(path, where, "{ } の形でない")
			continue
		var clip: Dictionary = rows[id]
		for key: String in clip:
			if not CLIP_KEYS.has(key):
				_error(path, "%s.%s" % [where, key], "知らないキー")
		if not _is_number(clip.get("length")) or float(clip["length"]) <= 0.0:
			_error(path, where + ".length", "0 より大きい数でない: %s" % clip.get("length"))
			continue
		if not clip.get("loop") is bool:
			_error(path, where + ".loop", "true か false でない: %s" % clip.get("loop"))
			clip["loop"] = false
		if clip.has("speed") and (not _is_number(clip["speed"]) or float(clip["speed"]) <= 0.0):
			_error(path, where + ".speed", "0 より大きい数でない: %s" % clip["speed"])
			clip.erase("speed")
		clip["events"] = MoveData.parse_events("%s: %s" % [path, where], clip.get("events", []))
		for event: Dictionary in clip["events"]:
			if event["time"] < 0.0 or event["time"] > float(clip["length"]):
				_error(path, where + ".events", "時刻が 0〜%s 秒（クリップの長さ）に収まらない: %s" % [clip["length"], event["time"]])
		clips[StringName(id)] = clip
	return clips


func _read_sway(path: String, rows: Variant) -> Array:
	var chains := []
	if not rows is Array:
		_error(path, "sway", "[ ] の形でない")
		return chains
	for index: int in (rows as Array).size():
		var where := "sway[%d]" % index
		if not rows[index] is Dictionary:
			_error(path, where, "{ } の形でない")
			continue
		var chain: Dictionary = rows[index]
		var ok := true
		for key: String in SWAY_NAMES:
			if not chain.get(key) is String:
				_error(path, "%s.%s" % [where, key], "骨の名前でない: %s" % chain.get(key))
				ok = false
		for key: String in chain:
			if SWAY_NUMBERS.has(key):
				if not _is_number(chain[key]):
					_error(path, "%s.%s" % [where, key], "数でない: %s" % chain[key])
					ok = false
			elif not SWAY_NAMES.has(key):
				_error(path, "%s.%s" % [where, key], "知らないキー")
		if ok:
			chains.append(chain)
	return chains


func _load_shop(path: String) -> void:
	var rows: Variant = _read_file(path, ["shop"], [], false).get("shop", [])
	if not rows is Array:
		_error(path, "shop", "[ ] の形でない")
		return
	for index: int in (rows as Array).size():
		var row: Dictionary = rows[index] if rows[index] is Dictionary else {}
		var ok := row.get("item") is String and _is_number(row.get("price")) and _is_number(row.get("stock"))
		if not ok or row.size() != SHOP_KEYS.size():
			_error(path, "shop[%d]" % index, "キーは %s の 3 つ" % "・".join(SHOP_KEYS))
		elif not _items.has(StringName(row["item"] as String)):
			_error(path, "shop[%d].item" % index, "data/items.json にない: %s" % row["item"])
		else:
			_shop.append({"item": StringName(row["item"] as String), "price": int(row["price"]), "stock": int(row["stock"])})


## 会話 1 つは { }。キーは data/README.md の「会話」。
func _load_dialogues(path: String) -> void:
	var rows := _read_table(path, "dialogue", false)
	for id: String in rows:
		if not rows[id] is Dictionary:
			_error(path, id, "{ } の形でない")
			continue
		var row: Dictionary = rows[id]
		for key: String in row:
			if DIALOGUE_LISTS.has(key):
				if not row[key] is Array or not (row[key] as Array).all(func(each: Variant) -> bool: return each is String):
					_error(path, "%s.%s" % [id, key], "文字の並びでない")
					row[key] = []
			elif key not in ["who", "kind", "flag"]:
				_error(path, "%s.%s" % [id, key], "知らないキー")
		if not _npcs.has(StringName(str(row.get("who")))):
			_error(path, id + ".who", "data/npcs.json にない: %s" % row.get("who"))
		if not DIALOGUE_KINDS.has(str(row.get("kind"))):
			_error(path, id + ".kind", "%s のどれでもない: %s" % ["・".join(DIALOGUE_KINDS), row.get("kind")])
		if (row.get("lines", []) as Array).is_empty():
			_error(path, id + ".lines", "文がない")
		for flag: String in [row.get("flag", "a.npc.none")] + row.get("needs", []) + row.get("unless", []):
			if not ProgressData.is_flag(flag):
				_error(path, id, "印の形が違う: %s" % flag)
		for other: String in row.get("repeats", []):
			if not rows.has(other):
				_error(path, id + ".repeats", "ない会話: %s" % other)
		_dialogues[StringName(id)] = row


func _load_texts(path: String, key: String) -> void:
	var rows := _read_table(path, key, false)
	for id: String in rows:
		if not rows[id] is String:
			_error(path, id, "文字でない: %s" % rows[id])
		elif _texts.has(StringName(id)):
			_error(path, id, "同じキーがほかの文言のファイルにもある")
		else:
			_texts[StringName(id)] = rows[id]


# --- 参照の確認 ---

## 技のクリップ・次の段・時刻が、同じファイルの中で合っているか。
func _check_moves(path: String, character: StringName) -> void:
	for id: StringName in _moves[character]:
		var move: MoveData = _moves[character][id]
		var where := "moves.%s." % id
		if move.next != &"" and not _moves[character].has(move.next):
			_error(path, where + "next", "ない技: %s" % move.next)
		if move.clip == &"":
			continue  # 必須のキーがないことは MoveData が知らせている
		if not _clips[character].has(move.clip):
			_error(path, where + "clip", "clips にない: %s" % move.clip)
			continue
		var length: float = _clips[character][move.clip]["length"]
		var spans: Dictionary[String, Vector2] = {
			"lunge": Vector2(move.lunge.x, move.lunge.y), "track_until": Vector2(0.0, move.track_until),
			"hold_at": Vector2(0.0, maxf(move.hold_at, 0.0)),
		}
		for index: int in move.active.size():
			spans["active[%d]" % index] = move.active[index]
		for index: int in move.guard.size():
			spans["guard[%d]" % index] = move.guard[index]
		for index: int in move.armor.size():
			spans["armor[%d]" % index] = Vector2(move.armor[index].x, move.armor[index].y)
		for index: int in move.events.size():
			spans["events[%d]" % index] = Vector2(0.0, move.events[index]["time"])
		for key: String in ["cancel_attack", "cancel_dodge", "cancel_move"]:
			if move.get(key) != INF:
				spans[key] = Vector2(0.0, move.get(key))
		for key: String in spans:
			if spans[key].x < 0.0 or spans[key].y < spans[key].x or spans[key].y > length:
				_error(path, where + key, "時刻が 0〜%s 秒（クリップの長さ）に収まらないか、順が逆" % length)


## ファイルをまたぐ参照。相手のファイルがまだ無いものは _pending に並べる。
func _check_references() -> void:
	for id: StringName in _weapons:
		var weapon := _weapons[id]
		if weapon.light.is_empty():
			_error("data/weapons.json", "%s.light" % id, "技が 1 つもない")
		for move_id: StringName in weapon.light:
			_check_move("data/weapons.json", "%s.light" % id, PLAYER, move_id)
		_check_move("data/weapons.json", "%s.heavy" % id, PLAYER, weapon.heavy)
		_check_move("data/weapons.json", "%s.run" % id, PLAYER, weapon.run)
		_check_move("data/weapons.json", "%s.dodge" % id, PLAYER, weapon.dodge)
	for id: StringName in _interactions:
		_check_interaction(id, _interactions[id])
	if not _shields.has(SHIELD):
		_error("data/weapons.json", "shields.%s" % SHIELD, "盾がない")
	for id: StringName in _arts:
		_check_move("data/bell_arts.json", "%s.move" % id, PLAYER, _arts[id].move)
	for id: StringName in _enemies:
		for move_id: StringName in _enemies[id].moves:
			_check_move("data/enemies.json", "%s.moves" % id, id, move_id)
	for id: StringName in _bosses:
		for phase: BossPhaseData in _bosses[id].phases:
			for move_id: StringName in phase.moves:
				_check_move("data/bosses.json", "%s.moves" % phase.id, id, move_id)
			for move_id: StringName in phase.unlock_below.keys() + phase.weights.keys():
				if not phase.moves.has(move_id):
					_error("data/bosses.json", "%s の unlock_below か weights" % phase.id, "moves にない技: %s" % move_id)
		for rule: BossRuleData in _bosses[id].rules:
			for move_id: StringName in rule.moves + ([rule.after_move] as Array[StringName]):
				_check_move("data/bosses.json", rule.id, id, move_id)
	for id: StringName in _regions:
		if _regions[id].scene != "" and not ResourceLoader.exists(_regions[id].scene):
			_pending.append(_regions[id].scene.trim_prefix("res://"))
	for id: StringName in _items:
		if (_items[id].kind == &"weapon" and not _weapons.has(id)) or (_items[id].kind == &"art" and not _arts.has(id)):
			_error("data/items.json", "%s.kind" % id, "同じ ID の武器か鐘技がない")
	for id: StringName in _npcs:
		for place: StringName in _npcs[id].places:
			var flag := _npcs[id].places[place]
			if flag != &"" and not ProgressData.is_flag(flag):
				_error("data/npcs.json", "%s.places.%s" % [id, place], "印の形が違う: %s" % flag)
	for id: StringName in _dialogues:
		var who := StringName(str(_dialogues[id].get("who")))
		for place: String in _dialogues[id].get("places", []):
			if _npcs.has(who) and not _npcs[who].places.has(StringName(place)):
				_error("data/text/dialogue.json", "%s.places" % id, "data/npcs.json の places にない部屋: %s" % place)
	if _growth.upgrade_shards.size() != _growth.upgrade_echoes.size():
		_error("data/growth.json", "upgrade_echoes", "upgrade_shards と数が違う")


func _check_move(path: String, key: String, character: StringName, move_id: StringName) -> void:
	var file := "data/moves/%s.json" % character
	if not _moves.has(character):
		if character == PLAYER:
			_error(path, key, "%s がない" % file)
		elif not _pending.has(file):
			_pending.append(file)
	elif move_id != &"" and not _moves[character].has(move_id):
		_error(path, key, "%s にない技: %s" % [file, move_id])


## 物を使う動きが、知らせる時刻の event を持っているか。無いと、使っても何も起きない。
func _check_interaction(id: StringName, data: InteractData) -> void:
	for clip: StringName in [data.clip, data.hold, data.after]:
		if clip != &"" and not _clips.get(PLAYER, {}).has(clip):
			_error("data/player.json", id, "data/moves/player.json にないクリップ: %s" % clip)
			return
	if data.clip == &"":
		return
	for event: Dictionary in _clips[PLAYER][data.clip]["events"]:
		if event["name"] == &"use" and event["value"] == String(data.use):
			return
	_error("data/player.json", "%s.use" % id, "%s の events に use の %s がない" % [data.clip, data.use])


func _is_number(value: Variant) -> bool:
	return value is float or value is int


func _error(path: String, key: String, message: String) -> void:
	push_error("%s: %s%s" % [path, key + ": " if key != "" else "", message])


func _print_summary(errors: int) -> void:
	var clip_count := 0
	var move_count := 0
	for character: StringName in _clips:
		clip_count += _clips[character].size()
		move_count += _moves[character].size()
	print("DataDB: 誤り %d 件 | 武器 %d、盾 %d、鐘技 %d、敵 %d、ボス %d、区域 %d、道具 %d、店 %d、文言 %d、会話 %d | moves %d 人、クリップ %d、技 %d" % [
		errors, _weapons.size(), _shields.size(), _arts.size(), _enemies.size(), _bosses.size(), _regions.size(),
		_items.size(), _shop.size(), _texts.size(), _dialogues.size(), _clips.size(), clip_count, move_count,
	])
	if not _pending.is_empty():
		print("DataDB: まだ無いファイル %d: %s" % [_pending.size(), "、".join(_pending)])
