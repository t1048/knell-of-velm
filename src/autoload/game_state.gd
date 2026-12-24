extends Node
## 1 周の進行。能力・残響・所持品・フラグの唯一の正本（architecture.md 5.8・10 章）。
## 変えるのはここの関数だけ。変わったことは Events と下の 2 つのシグナルで知らせる。
## 保存を読んだときに出すのは下の 2 つだけ（Events は「遊んでいて起きたこと」に使う）。
## 中身と値の点検は src/save/progress_data.gd、式は GrowthData、保存は SaveManager。

signal stats_changed  ## 能力か、武器の強化が変わった
signal inventory_changed

const SHARD := &"bell_shard"

var _now := ProgressData.new()


func _ready() -> void:
	reset_new()


func _process(delta: float) -> void:
	if Game.get_mode() in [Game.Mode.PLAYING, Game.Mode.SCRIPTED, Game.Mode.DEAD]:
		_now.play_seconds += delta


func reset_new() -> void:
	from_dict({})


func to_dict() -> Dictionary:
	return _now.to_dict()


## 使えない値は既定値へ直して続ける。
func from_dict(data: Dictionary) -> void:
	_now = ProgressData.from_dict(data)
	if OS.is_debug_build() and not _now.fixes.is_empty():
		print("GameState: 直した値 %d: %s" % [_now.fixes.size(), "、".join(_now.fixes)])
	stats_changed.emit()
	inventory_changed.emit()


# --- 能力 ---

func get_level() -> int:
	return _now.get_level()


func get_stat(stat: Defs.Stat) -> int:
	return _now.stats[stat]


func get_level_cost() -> int:
	return DataDB.get_growth().get_level_cost(get_level())


func is_stat_full(stat: Defs.Stat) -> bool:
	return get_stat(stat) >= DataDB.get_growth().stat_max


## 残響が足りないか、能力が上限なら false。何も減らない。
func level_up(stat: Defs.Stat) -> bool:
	if is_stat_full(stat) or not spend_echoes(get_level_cost()):
		return false
	_now.stats[stat] += 1
	stats_changed.emit()
	return true


func get_max_health() -> float:
	return DataDB.get_growth().get_health(get_stat(Defs.Stat.VITALITY))


func get_max_stamina() -> float:
	return DataDB.get_growth().get_stamina(get_stat(Defs.Stat.ENDURANCE))


func get_max_poise() -> float:
	return DataDB.get_growth().get_poise(get_stat(Defs.Stat.ENDURANCE))


## 技の倍率を掛ける前の攻撃力。plus に 1 を渡すと、もう 1 段階強化した値（鍛冶の画面の「前 → 後」）。
func get_attack_power(weapon_id: StringName, plus: int = 0) -> float:
	return DataDB.get_growth().get_weapon_power(DataDB.get_weapon(weapon_id), get_weapon_level(weapon_id) + plus,
			get_stat(Defs.Stat.STRENGTH), get_stat(Defs.Stat.RESONANCE))


## 鐘技の威力。攻撃しない技は 0。
func get_art_power(art_id: StringName) -> float:
	return DataDB.get_art(art_id).power * DataDB.get_growth().get_art_scale(get_stat(Defs.Stat.RESONANCE))


## 命中や受け流しで得る共鳴ゲージに掛ける倍率。
func get_resonance_gain() -> float:
	return DataDB.get_growth().get_gain_scale(get_stat(Defs.Stat.RESONANCE))


## 能力で変わる値の全部。raise に能力を渡すと、それを 1 上げた後の値（能力を高める画面の「前 → 後」）。
func get_derived(raise: int = -1) -> Dictionary[StringName, float]:
	var steps: Dictionary[Defs.Stat, int] = {}
	if raise >= 0:
		steps[raise] = 1
	return preview_derived(steps)


## 能力をそれぞれ steps だけ上げた後の、能力で変わる値の全部。書いていない能力は今のまま。
func preview_derived(steps: Dictionary[Defs.Stat, int]) -> Dictionary[StringName, float]:
	var growth := DataDB.get_growth()
	var stats: Dictionary[Defs.Stat, int] = _now.stats.duplicate()
	for stat: Defs.Stat in steps:
		stats[stat] = mini(stats[stat] + steps[stat], growth.stat_max)
	var resonance := stats[Defs.Stat.RESONANCE]
	return {
		&"health": growth.get_health(stats[Defs.Stat.VITALITY]),
		&"stamina": growth.get_stamina(stats[Defs.Stat.ENDURANCE]),
		&"poise": growth.get_poise(stats[Defs.Stat.ENDURANCE]),
		&"attack": growth.get_weapon_power(DataDB.get_weapon(_now.weapon), get_weapon_level(_now.weapon),
				stats[Defs.Stat.STRENGTH], resonance),
		&"art": DataDB.get_art(ProgressData.START_ART).power * growth.get_art_scale(resonance),
		&"parry_gain": growth.resonance_parry * growth.get_gain_scale(resonance),
	}


# --- 残響と響き溜まり ---

func get_echoes() -> int:
	return _now.echoes


## 上限で止まる。
func add_echoes(amount: int) -> void:
	if amount > 0:
		_set_echoes(mini(_now.echoes + amount, ProgressData.ECHO_LIMIT))


## 足りなければ false。何も減らない。
func spend_echoes(amount: int) -> bool:
	if amount < 0 or amount > _now.echoes:
		return false
	_set_echoes(_now.echoes - amount)
	return true


## 死亡。持っていた残響を全部落とす。前の響き溜まりは消える（残響が 0 でも消え、新しい溜まりはできない）。
## 位置は「最後に立っていた安全な床」。渡す側は SafeGround の値をそのまま渡す（architecture.md 8.2）。
func drop_echoes(region: StringName, position: Vector3) -> void:
	var amount := _now.echoes
	_now.pool = {"region": region, "position": position, "amount": amount} if amount > 0 else {}
	_set_echoes(0)
	Events.echo_pool_changed.emit(amount > 0)


## {} か {"region","position","amount"}。
func get_echo_pool() -> Dictionary:
	return _now.pool.duplicate()


## 拾った残響の数。溜まりが無ければ 0。
func collect_echo_pool() -> int:
	if _now.pool.is_empty():
		return 0
	var amount: int = _now.pool["amount"]
	_now.pool = {}
	add_echoes(amount)
	Events.echo_pool_changed.emit(false)
	return amount


# --- 所持品・武器・鐘技 ---

## 武器と鐘技は、持っていれば 1。
func get_item_count(id: StringName) -> int:
	return 1 if _now.weapons.has(id) or _now.arts.has(id) else _now.items.get(id, 0)


## 持っている道具の全部（武器と鐘技を除く）。写しを返す。
func get_items() -> Dictionary[StringName, int]:
	return _now.items.duplicate()


## 武器・鐘技の ID なら、使えるようになる。澄み水の器なら、最大が 1 増えて、その分も満ちる。
func add_item(id: StringName, count: int = 1) -> void:
	if count <= 0:
		return
	if DataDB.get_ids(&"weapon").has(id):
		if not _now.weapons.has(id):
			_now.weapons[id] = 0
	elif DataDB.get_ids(&"art").has(id):
		if not _now.arts.has(id):
			_now.arts.append(id)
	elif ProgressData.is_known(&"item", id):
		var room := _now.get_charges_max()
		_now.items[id] = mini(_now.items.get(id, 0) + count, ProgressData.COUNT_LIMIT)
		_set_charges(_now.charges + _now.get_charges_max() - room)
	else:
		push_error("GameState: 無い道具: %s" % id)
		return
	Events.item_gained.emit(id, count)
	inventory_changed.emit()


## 足りなければ false。武器と鐘技は手放せない。
func remove_item(id: StringName, count: int = 1) -> bool:
	var left: int = _now.items.get(id, 0) - count
	if count <= 0 or left < 0:
		return false
	if left == 0:
		_now.items.erase(id)
	else:
		_now.items[id] = left
	_set_charges(_now.charges)  # 器が減っても、最大を超えない
	inventory_changed.emit()
	return true


## 残響の欠片を 1 つ使う。欠片でないか、持っていなければ false。
func use_echo_item(id: StringName) -> bool:
	if not _now.items.has(id) or DataDB.get_item(id).echoes <= 0 or not remove_item(id):
		return false
	add_echoes(DataDB.get_item(id).echoes)
	return true


## 店の残りの数。売っていなければ 0。
func get_shop_left(id: StringName) -> int:
	return maxi(_get_shop_row(id).get("stock", 0) - _now.bought.get(id, 0), 0)


## 売り切れか、残響が足りなければ false。
func buy_item(id: StringName) -> bool:
	if get_shop_left(id) <= 0 or not spend_echoes(_get_shop_row(id)["price"]):
		return false
	_now.bought[id] = _now.bought.get(id, 0) + 1
	add_item(id)
	return true


## 売れない物か、持っていなければ false。売った物は店に並ばない。
func sell_item(id: StringName) -> bool:
	if not _now.items.has(id) or DataDB.get_item(id).sell_price <= 0 or not remove_item(id):
		return false
	add_echoes(DataDB.get_item(id).sell_price)
	return true


## 並びは data/weapons.json の順。拾った順によらない。
func get_owned_weapons() -> Array[StringName]:
	return DataDB.get_ids(&"weapon").filter(func(id: StringName) -> bool: return _now.weapons.has(id))


func get_current_weapon() -> StringName:
	return _now.weapon


## 持っていない武器は無視する。
func set_current_weapon(id: StringName) -> void:
	if id != _now.weapon and _now.weapons.has(id):
		_now.weapon = id
		Events.weapon_changed.emit(id)


func get_weapon_level(id: StringName) -> int:
	return _now.weapons.get(id, 0)


## 次の段階に要る物 {"shards","echoes"}。持っていないか、最大まで強化していれば {}。
func get_upgrade_cost(id: StringName) -> Dictionary[StringName, int]:
	var growth := DataDB.get_growth()
	var level := get_weapon_level(id)
	if not _now.weapons.has(id) or level >= mini(growth.upgrade_shards.size(), growth.upgrade_echoes.size()):
		return {}
	return {&"shards": growth.upgrade_shards[level], &"echoes": growth.upgrade_echoes[level]}


## 鐘片か残響が足りないか、もう最大なら false。何も減らない。
func upgrade_weapon(id: StringName) -> bool:
	var cost := get_upgrade_cost(id)
	if cost.is_empty() or get_item_count(SHARD) < cost[&"shards"] or not spend_echoes(cost[&"echoes"]):
		return false
	remove_item(SHARD, cost[&"shards"])
	_now.weapons[id] += 1
	stats_changed.emit()
	return true


func get_owned_arts() -> Array[StringName]:
	return DataDB.get_ids(&"art").filter(func(id: StringName) -> bool: return _now.arts.has(id))


func get_current_art() -> StringName:
	return _now.art


## 持っていない鐘技は無視する。
func set_current_art(id: StringName) -> void:
	if id != _now.art and _now.arts.has(id):
		_now.art = id
		Events.art_changed.emit(id)


# --- 澄み水 ---

func get_heal_charges() -> int:
	return _now.charges


func get_heal_max() -> int:
	return _now.get_charges_max()


## 残っていなければ false。
func use_heal() -> bool:
	if _now.charges <= 0:
		return false
	_set_charges(_now.charges - 1)
	return true


## 休息。回復数を満タンにする。
func refill() -> void:
	_set_charges(get_heal_max())


# --- 印と灯鐘 ---

func has_flag(id: StringName) -> bool:
	return _now.flags.has(id)


func set_flag(id: StringName, value: bool = true) -> void:
	if not ProgressData.is_flag(id):
		push_error("GameState: 印の形は <区域>.<種類>.<名前>: %s" % id)
	elif value != has_flag(id):
		if value:
			_now.flags[id] = true
		else:
			_now.flags.erase(id)
		Events.flag_changed.emit(id, value)


## 打ち直した三つの鐘の数 0〜3。
func count_tolls() -> int:
	return _now.count_tolls()


func is_bell_lit(id: StringName) -> bool:
	return _now.bells.has(id)


## 見つけた灯鐘。見つけた順。
func get_lit_bells() -> Array[StringName]:
	return _now.bells.duplicate()


## まだ打っていなければ &""。
func get_last_bell() -> StringName:
	return _now.last_bell


## 休息する灯鐘。初めて打つ灯鐘なら、ここで見つけたことになり Events.bell_lit が出る。
func set_last_bell(id: StringName) -> void:
	if ProgressData.find_region(id) == &"":
		push_error("GameState: data/regions.json にない灯鐘: %s" % id)
		return
	_now.last_bell = id
	if not is_bell_lit(id):
		_now.bells.append(id)
		Events.bell_lit.emit(id)


## 再開・復帰する区域。最後の灯鐘のある区域で、まだ打っていなければ始まりの区域。
func get_resume_region() -> StringName:
	return _now.get_region()


func get_play_seconds() -> float:
	return _now.play_seconds


# --- 中 ---

func _set_echoes(total: int) -> void:
	var delta := total - _now.echoes
	_now.echoes = total
	if delta != 0:
		Events.echoes_changed.emit(total, delta)


func _set_charges(count: int) -> void:
	var most := get_heal_max()
	var next := clampi(count, 0, most)
	if next != _now.charges:
		_now.charges = next
		Events.heal_charges_changed.emit(next, most)


func _get_shop_row(id: StringName) -> Dictionary:
	for row: Dictionary in DataDB.get_shop():
		if row["item"] == id:
			return row
	return {}
