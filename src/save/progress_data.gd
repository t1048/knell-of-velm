class_name ProgressData
extends RefCounted
## 1 周の進行の中身。セーブの本文との行き来と、読んだ値の点検（architecture.md 10 章）。
## 変えるのは GameState だけ。from_dict は何を渡しても落ちず、使えない値は既定値へ直して fixes に残す。

const START_WEAPON := &"keeper_sword"
const START_ART := &"art_shockwave"
const VESSEL := &"clear_vessel"
const TOLLS: Array[StringName] = [&"a.bell.rung", &"b.bell.rung", &"c.bell.rung"]  ## 打ち直す三つの鐘
const ECHO_LIMIT := 999999
const COUNT_LIMIT := 99  ## 道具 1 種の数
const SECONDS_LIMIT := 3600.0 * 999.0
const POSITION_LIMIT := 1000.0  ## 区域はこの広さ m に収まる
const STAT_KEYS: Dictionary[Defs.Stat, String] = {
	Defs.Stat.VITALITY: "vitality", Defs.Stat.ENDURANCE: "endurance",
	Defs.Stat.STRENGTH: "strength", Defs.Stat.RESONANCE: "resonance",
}

var play_seconds: float = 0.0
var last_bell: StringName  ## まだ打っていなければ空
var bells: Array[StringName] = []  ## 見つけた灯鐘。見つけた順
var stats: Dictionary[Defs.Stat, int] = {}
var echoes: int = 0
var pool: Dictionary = {}  ## 響き溜まり。{} か {"region": StringName, "position": Vector3, "amount": int}
var items: Dictionary[StringName, int] = {}  ## 武器と鐘技は入れない
var bought: Dictionary[StringName, int] = {}  ## 店で買った数。売り切れを保つ
var weapons: Dictionary[StringName, int] = {}  ## 武器 → 強化の段階
var weapon: StringName = START_WEAPON
var arts: Array[StringName] = []
var art: StringName = START_ART
var charges: int = 0  ## 澄み水の残り
var flags: Dictionary[StringName, bool] = {}
var fixes: PackedStringArray = []  ## 直した所。debug のログに出す

var _complain: bool = false


## 空の {} なら、始めたばかりの進行。
static func from_dict(source: Dictionary) -> ProgressData:
	var data := ProgressData.new()
	data._read(source)
	return data


func to_dict() -> Dictionary:
	var stat_rows := {}
	for stat: Defs.Stat in STAT_KEYS:
		stat_rows[STAT_KEYS[stat]] = stats[stat]
	var body := {
		"play_seconds": snappedf(play_seconds, 0.1), "last_bell": last_bell, "bells": bells, "stats": stat_rows,
		"echoes": echoes, "items": items, "shop_bought": bought, "weapons": weapons, "current_weapon": weapon,
		"arts": arts, "current_art": art, "heal_charges": charges, "flags": flags.keys(),
	}
	if not pool.is_empty():
		var at: Vector3 = pool["position"]
		body["echo_pool"] = {"region": pool["region"], "position": [at.x, at.y, at.z], "amount": pool["amount"]}
	return body


func get_level() -> int:
	var level := 1
	for stat: Defs.Stat in stats:
		level += stats[stat] - DataDB.get_growth().stat_start
	return level


func get_charges_max() -> int:
	var growth := DataDB.get_growth()
	return mini(growth.heal_start + items.get(VESSEL, 0), growth.heal_max)


## 打ち直した鐘の数 0〜3。
func count_tolls() -> int:
	return TOLLS.reduce(func(count: int, flag: StringName) -> int: return count + int(flags.has(flag)), 0)


## 再開する区域。灯鐘を打つ前は、開始点のある区域。
func get_region() -> StringName:
	return find_region(last_bell) if last_bell != &"" else find_start_region()


## 灯鐘のある区域。無い灯鐘なら空。
static func find_region(bell: StringName) -> StringName:
	for region: StringName in DataDB.get_ids(&"region"):
		if DataDB.get_region(region).bells.has(bell):
			return region
	return &""


static func find_start_region() -> StringName:
	for region: StringName in DataDB.get_ids(&"region"):
		if DataDB.get_region(region).start_marker != &"":
			return region
	return &""


## 印の形 <区域>.<種類>.<名前>（architecture.md 6.4）。
static func is_flag(id: String) -> bool:
	var parts := id.split(".")
	return parts.size() == 3 and Array(parts).all(func(part: String) -> bool: return part.is_valid_ascii_identifier())


## 表にある ID か。表がまだ無い・読めないときは、形だけを見る（持ち物を消さないため）。
static func is_known(kind: StringName, id: String) -> bool:
	var ids := DataDB.get_ids(kind)
	return id.is_valid_ascii_identifier() and (ids.is_empty() or ids.has(StringName(id)))


# --- 点検 ---

func _read(source: Dictionary) -> void:
	_complain = not source.is_empty()
	var growth := DataDB.get_growth()
	play_seconds = _number(source, "play_seconds", 0.0, SECONDS_LIMIT, 0.0)
	echoes = roundi(_number(source, "echoes", 0, ECHO_LIMIT, 0))
	var stat_rows := _table(source, "stats")
	for stat: Defs.Stat in STAT_KEYS:
		stats[stat] = roundi(_number(stat_rows, STAT_KEYS[stat], growth.stat_start, growth.stat_max, growth.stat_start))
	items = _counts(source, "items", &"item", COUNT_LIMIT)
	bought = _counts(source, "shop_bought", &"item", COUNT_LIMIT)
	weapons = _counts(source, "weapons", &"weapon", growth.upgrade_shards.size())
	if not weapons.has(START_WEAPON):
		weapons[START_WEAPON] = 0
		_fix("weapons", "初めの武器がない")
	arts = _ids(source, "arts", func(id: String) -> bool: return is_known(&"art", id))
	if not arts.has(START_ART):
		arts.push_front(START_ART)
		_fix("arts", "初めの鐘技がない")
	weapon = _choice(source, "current_weapon", weapons.keys(), START_WEAPON)
	art = _choice(source, "current_art", arts, START_ART)
	bells = _ids(source, "bells", func(id: String) -> bool: return find_region(StringName(id)) != &"")
	last_bell = _choice(source, "last_bell", bells + [&""], bells.back() if not bells.is_empty() else &"")
	for flag: StringName in _ids(source, "flags", is_flag):
		flags[flag] = true
	charges = roundi(_number(source, "heal_charges", 0, get_charges_max(), get_charges_max()))
	_read_pool(source.get("echo_pool"))


## 1 か所でも使えなければ、溜まりごと無しにする。
func _read_pool(source: Variant) -> void:
	if source == null:
		return  # 無いのがふつう
	if source is Dictionary:
		var row: Dictionary = source
		var at: Variant = row.get("position")
		var amount: Variant = row.get("amount")
		if row.get("region") is String and is_known(&"region", row["region"]) and at is Array and (at as Array).size() == 3 \
				and (at as Array).all(func(value: Variant) -> bool: return _is_within(value, -POSITION_LIMIT, POSITION_LIMIT)) \
				and _is_within(amount, 1, ECHO_LIMIT):
			pool = {"region": StringName(row["region"] as String), "position": Vector3(at[0], at[1], at[2]), "amount": roundi(amount)}
			return
	_fix("echo_pool", source)


func _number(source: Dictionary, key: String, low: float, high: float, fallback: float) -> float:
	var value: Variant = source.get(key)
	if _is_within(value, low, high):
		return value
	_fix(key, value)
	return clampf(value, low, high) if _is_within(value, -INF, INF) else fallback


func _counts(source: Dictionary, key: String, kind: StringName, high: int) -> Dictionary[StringName, int]:
	var result: Dictionary[StringName, int] = {}
	var rows := _table(source, key)
	for id: Variant in rows:
		var count := roundi(_number(rows, str(id), 0, high, 0))
		if not is_known(kind, str(id)):
			_fix(key, id)
		elif count > 0 or kind == &"weapon":
			result[StringName(str(id))] = count
	return result


## 重なりは 1 つにまとめる。
func _ids(source: Dictionary, key: String, accepts: Callable) -> Array[StringName]:
	var result: Array[StringName] = []
	var rows: Variant = source.get(key)
	if not rows is Array:
		_fix(key, rows)
		return result
	for id: Variant in rows as Array:
		if not (id is String and accepts.call(id)):
			_fix(key, id)
		elif not result.has(StringName(id as String)):
			result.append(StringName(id as String))
	return result


func _choice(source: Dictionary, key: String, choices: Array, fallback: StringName) -> StringName:
	var value: Variant = source.get(key)
	if value is String and choices.has(StringName(value as String)):
		return StringName(value as String)
	_fix(key, value)
	return fallback


func _table(source: Dictionary, key: String) -> Dictionary:
	if source.get(key) is Dictionary:
		return source[key]
	_fix(key, source.get(key))
	return {}


func _is_within(value: Variant, low: float, high: float) -> bool:
	return (value is float or value is int) and is_finite(value) and value >= low and value <= high


func _fix(key: String, value: Variant) -> void:
	if _complain:
		fixes.append("%s: %s" % [key, str(value).left(60)])
