class_name MoveData
extends RefCounted
## 技 1 つ。data/moves/<ID>.json の moves の 1 項目（architecture.md 9.2）。
## フィールドの名前は JSON のキーと同じ。時刻はクリップの先頭からの秒。

const REQUIRED: Array[String] = ["clip", "active"]
const DAMAGE_TYPES: Dictionary[String, Defs.DamageType] = {
	"physical": Defs.DamageType.PHYSICAL,
	"resonance": Defs.DamageType.RESONANCE,
	"fire": Defs.DamageType.FIRE,
}
const WEIGHTS: Dictionary[String, Defs.HitWeight] = {
	"light": Defs.HitWeight.LIGHT,
	"heavy": Defs.HitWeight.HEAVY,
	"knockdown": Defs.HitWeight.KNOCKDOWN,
}

var id: StringName
var clip: StringName
var active: Array[Vector2] = []  ## 判定の並び。x = 開始、y = 終了。同じなら、その瞬間に飛び道具や輪を出す
var hitbox: StringName
var cancel_attack: float = INF  ## INF = 技が終わるまで移れない
var cancel_dodge: float = INF
var cancel_move: float = INF
var next: StringName  ## 次の段。空なら無し
var track_until: float = 0.0
var lunge: Vector3  ## x = 開始、y = 終了、z = 進む距離 m
var mult: float = 1.0  ## プレイヤーの技の倍率
var damage: float = 0.0  ## 敵の技の攻撃力（区域の倍率の前）
var damage_type: Defs.DamageType = Defs.DamageType.PHYSICAL
var stamina: float = 0.0
var poise: float = 0.0
var guard_stamina: float = 0.0
var guardable: Array[bool] = []  ## active と同じ数。JSON では bool 1 つでもよい
var parryable: Array[bool] = []  ## active と同じ数。JSON では bool 1 つでもよい
var evadable: bool = true
var weight: Defs.HitWeight = Defs.HitWeight.LIGHT
var hit_stop: float = 0.06
var armor: Array[Vector3] = []  ## 踏ん張り。x = 開始、y = 終了、z = 量
var events: Array[Dictionary] = []  ## {"time": float, "name": StringName, "value": String}
var hold_at: float = -1.0  ## 溜めで止める時刻。負なら溜められない
var hold_max: float = 0.0
var charged_mult: float = 1.0
var charged_poise: float = 1.0
var range: Vector2 = Vector2(0.0, INF)  ## 敵が使う距離。x = 最小、y = 最大
var weight_ai: float = 1.0  ## 敵の抽選の重み
var weight_guarded: float = -1.0  ## 相手が盾を構え続けているときの重み。負なら weight_ai のまま
var guard: Array[Vector2] = []  ## 敵の盾が体を隠している区間。正面の軽攻撃を防ぎ、技は止まらない
var cooldown: float = 0.0
var angle: float = 180.0  ## 敵が使う角度。正面からの片側の度

var _where: String


static func from_dict(id: StringName, source: Dictionary) -> MoveData:
	var move := MoveData.new()
	move.id = id
	move._where = "MoveData %s" % id
	for key: String in REQUIRED:
		if not source.has(key):
			push_error("%s: 必須のキー %s がない" % [move._where, key])
	# 判定の数を先に決める（guardable と parryable の数をそろえるため）。
	for pair: PackedFloat64Array in move._rows("active", source.get("active", []), 2):
		move.active.append(Vector2(pair[0], pair[1]))
	move.guardable = move._per_window("guardable", true)
	move.parryable = move._per_window("parryable", false)
	for key: Variant in source:
		move._apply(str(key), source[key])
	return move


## index 番目の判定をガードできるか。
func is_guardable(index: int) -> bool:
	return index >= 0 and index < guardable.size() and guardable[index]


## index 番目の判定を受け流せるか。
func is_parryable(index: int) -> bool:
	return index >= 0 and index < parryable.size() and parryable[index]


func _apply(key: String, value: Variant) -> void:
	match key:
		"active":
			pass  # from_dict で読み終えている
		"clip", "hitbox", "next":
			if value is String:
				set(key, StringName(value as String))
			else:
				_bad(key, value)
		"cancel_attack", "cancel_dodge", "cancel_move", "track_until", "mult", "damage", \
		"stamina", "poise", "guard_stamina", "hit_stop", "hold_at", "hold_max", \
		"charged_mult", "charged_poise", "weight_ai", "weight_guarded", "cooldown", "angle":
			if value is float or value is int:
				set(key, float(value))
			else:
				_bad(key, value)
		"evadable":
			if value is bool:
				evadable = value
			else:
				_bad(key, value)
		"guardable":
			guardable = _per_window(key, value)
		"parryable":
			parryable = _per_window(key, value)
		"damage_type":
			if DAMAGE_TYPES.has(str(value)):
				damage_type = DAMAGE_TYPES[str(value)]
			else:
				_bad(key, value)
		"weight":
			if WEIGHTS.has(str(value)):
				weight = WEIGHTS[str(value)]
			else:
				_bad(key, value)
		"lunge":
			for row: PackedFloat64Array in _rows(key, [value], 3):
				lunge = Vector3(row[0], row[1], row[2])
		"range":
			for row: PackedFloat64Array in _rows(key, [value], 2):
				range = Vector2(row[0], row[1])
		"guard":
			for row: PackedFloat64Array in _rows(key, value, 2):
				guard.append(Vector2(row[0], row[1]))
		"armor":
			for row: PackedFloat64Array in _rows(key, value, 3):
				armor.append(Vector3(row[0], row[1], row[2]))
		"events":
			events = parse_events(_where, value)
		_:
			push_error("%s: 知らないキー %s" % [_where, key])


## 数だけの行の並びを読む。形が違う行は知らせて飛ばす。
func _rows(key: String, value: Variant, size: int) -> Array[PackedFloat64Array]:
	var rows: Array[PackedFloat64Array] = []
	if not value is Array:
		_bad(key, value)
		return rows
	for item: Variant in value as Array:
		var row := PackedFloat64Array()
		if item is Array:
			for number: Variant in item as Array:
				if number is float or number is int:
					row.append(float(number))
		if row.size() == size and (item as Array).size() == size:
			rows.append(row)
		else:
			_bad(key, item)
	return rows


## bool 1 つなら全部の判定に広げ、並びなら判定の数と合うかを見る。
func _per_window(key: String, value: Variant) -> Array[bool]:
	var flags: Array[bool] = []
	if value is bool:
		flags.resize(active.size())
		flags.fill(value as bool)
		return flags
	var ok := value is Array and (value as Array).size() == active.size()
	if ok:
		for item: Variant in value as Array:
			ok = ok and item is bool
			flags.append(item is bool and item)
	if not ok:
		_bad(key, value)
		flags.resize(active.size())
	return flags


## [[秒, 名前, 値], …] を読む。技とクリップ（DataDB）で同じ形。
static func parse_events(where: String, value: Variant) -> Array[Dictionary]:
	var parsed: Array[Dictionary] = []
	if not value is Array:
		push_error("%s: events の値が正しくない: %s" % [where, value])
		return parsed
	for item: Variant in value as Array:
		var row: Array = item if item is Array else []
		if row.size() == 3 and (row[0] is float or row[0] is int):
			parsed.append({
				"time": float(row[0]), "name": StringName(str(row[1])), "value": str(row[2]),
			})
		else:
			push_error("%s: events の値が正しくない: %s" % [where, item])
	return parsed


func _bad(key: String, value: Variant) -> void:
	push_error("%s: %s の値が正しくない: %s" % [_where, key, value])
