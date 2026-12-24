class_name DataRow
extends RefCounted
## data/ の表の 1 行を、同じ名前のフィールドへ入れる共通の部品（architecture.md 9.3）。
## 継いだクラスの「_ で始まらない変数」がそのまま JSON のキーになる。技だけは MoveData が自分で読む。
## 形: 数、文字、真偽、[a, b] = Vector2、並び = Array[型]、表 = Dictionary[型, 型]。

var id: StringName  ## 表のキー。中身には書かない


## 知らないキー・欠けた必須キー・形の違う値は push_error で知らせ、既定値のまま続ける。
func read(row_id: StringName, source: Dictionary, required: Array[String]) -> void:
	id = row_id
	for key: String in required:
		if not source.has(key):
			push_error("%s: 必須のキー %s がない" % [_where(), key])
	var keys := get_keys()
	for key: Variant in source:
		if keys.has(str(key)):
			_read_field(str(key), source[key])
		else:
			push_error("%s: 知らないキー %s" % [_where(), key])


## JSON に書けるキーの一覧。
func get_keys() -> PackedStringArray:
	var keys := PackedStringArray()
	for property: Dictionary in get_property_list():
		var key: String = property["name"]
		if property["usage"] & PROPERTY_USAGE_SCRIPT_VARIABLE and key != "id" and not key.begins_with("_"):
			keys.append(key)
	return keys


func _read_field(key: String, value: Variant) -> void:
	var now: Variant = get(key)
	if now is Array:
		_read_array(key, value, now)
	elif now is Dictionary:
		_read_table(key, value, now)
	else:
		var converted: Variant = _convert(value, typeof(now))
		if converted == null:
			_bad(key, value)
		else:
			set(key, converted)


func _read_array(key: String, value: Variant, now: Array) -> void:
	if not value is Array:
		_bad(key, value)
		return
	var result := now.duplicate()  # 型付きのまま空にして使う
	result.clear()
	for item: Variant in value as Array:
		var converted: Variant = _convert(item, now.get_typed_builtin())
		if converted == null:
			_bad(key, item)
		else:
			result.append(converted)
	set(key, result)


func _read_table(key: String, value: Variant, now: Dictionary) -> void:
	if not value is Dictionary:
		_bad(key, value)
		return
	var result := now.duplicate()
	result.clear()
	for entry: Variant in value as Dictionary:
		var converted: Variant = _convert((value as Dictionary)[entry], now.get_typed_value_builtin())
		if converted == null:
			_bad("%s.%s" % [key, entry], (value as Dictionary)[entry])
		else:
			result[StringName(str(entry))] = converted
	set(key, result)


## 形が違えば null。JSON の数は小数で来るので、個数は端数がないことを確かめて int にする。
func _convert(value: Variant, type: int) -> Variant:
	var is_number := value is float or value is int
	match type:
		TYPE_FLOAT:
			return float(value) if is_number else null
		TYPE_INT:
			return int(value) if is_number and float(value) == floorf(float(value)) else null
		TYPE_BOOL:
			return value if value is bool else null
		TYPE_STRING:
			return value if value is String else null
		TYPE_STRING_NAME:
			return StringName(value as String) if value is String else null
		TYPE_VECTOR2:
			if value is Array and (value as Array).size() == 2:
				var x: Variant = _convert((value as Array)[0], TYPE_FLOAT)
				var y: Variant = _convert((value as Array)[1], TYPE_FLOAT)
				if x != null and y != null:
					return Vector2(x, y)
	return null


func _where() -> String:
	return "%s %s" % [(get_script() as Script).get_global_name(), id]


func _bad(key: String, value: Variant) -> void:
	push_error("%s: %s の値が正しくない: %s" % [_where(), key, value])
