class_name EnemyCombat
extends Node
## 敵の技 1 振り: 判定と踏ん張りの出し入れ、命中の値。EnemyBase の子。いつ何を出すかは EnemyBrain。
## 判定の開始と終わりが同じ技（火の玉・床を伝う輪）と、hitbox を書いていない技（塩の輪）は、判定を出さずに fired で知らせる。

signal fired(move: MoveData, index: int, hit: HitData)  ## 飛び道具や輪を出す瞬間

var _enemy: EnemyBase
var _move: MoveData  ## 今の技。攻撃していなければ null
var _armor: int = -1
var _hitboxes: Node


func setup(enemy: EnemyBase) -> void:
	_enemy = enemy
	_hitboxes = enemy.get_node(^"Hitboxes")
	enemy.get_anim().active_started.connect(_on_active_started)
	enemy.get_anim().active_ended.connect(_on_active_ended)


func begin(move: MoveData) -> void:
	_move = move
	_armor = -1
	_enemy.warn(move)
	_enemy.get_anim().play_action(move, 0.12)


## 技の状態を抜けるとき。ひるみ・崩れ・受け流し・死亡・休息・復帰で止められたときも、必ずここを通る。
## 防げない技の赤橙の光を消すのは、ここだけ（武器や体が光る敵は、自分の光も消す）。
func finish() -> void:
	Fx.detach(_enemy)
	_enemy.end_hitboxes()
	_enemy.get_poise().set_armor(0.0)
	_move = null


## 踏ん張りを技の区間に合わせる。入った瞬間に 1 回だけ入れる（受けて減った分を戻さない）。
func update_armor(time: float) -> void:
	var current := -1
	for index: int in _move.armor.size():
		if time >= _move.armor[index].x and time < _move.armor[index].y:
			current = index
	if current != _armor:
		_armor = current
		_enemy.get_poise().set_armor(_move.armor[current].z if current >= 0 else 0.0)


## 今の技の、盾が体を隠している区間か。
func is_shielded() -> bool:
	if _move == null:
		return false
	var time := _enemy.get_anim().get_time()
	return _move.guard.any(func(span: Vector2) -> bool: return time >= span.x and time < span.y)


func make_hit(move: MoveData, index: int) -> HitData:
	var hit := HitData.new()
	hit.attacker = _enemy
	hit.move_id = move.id
	hit.damage = _enemy.get_damage(move)
	hit.damage_type = move.damage_type
	hit.poise_damage = move.poise
	hit.guard_stamina = move.guard_stamina
	hit.weight = move.weight
	hit.direction = _enemy.get_facing()
	hit.guardable = move.is_guardable(index)
	hit.parryable = move.is_parryable(index)
	hit.evadable = move.evadable
	hit.hit_stop = move.hit_stop
	return hit


func _on_active_started(index: int) -> void:
	if _move == null:
		return
	var hit := make_hit(_move, index)
	if _move.active[index].y <= _move.active[index].x or _move.hitbox == &"":
		fired.emit(_move, index, hit)
		return
	var part := _hitboxes.get_node_or_null(NodePath(String(_move.hitbox)))
	if part is Hitbox:
		(part as Hitbox).begin(hit)
	elif part is HitboxGroup:
		(part as HitboxGroup).begin(hit)
	else:
		push_error("EnemyCombat: 判定 %s がない（%s/%s）" % [_move.hitbox, _enemy.actor_id, _move.id])


func _on_active_ended(_index: int) -> void:
	_enemy.end_hitboxes()
