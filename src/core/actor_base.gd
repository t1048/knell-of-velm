class_name ActorBase
extends CharacterBody3D
## プレイヤー・敵・ボスの体の土台（architecture.md 4.4）。前は −Z。
## 子ノードの名前は固定: Health、Stamina、Poise、Hurtbox、Hitboxes、StateMachine、Visual、Collision。
# STUB: CORE-8 … 命中の処理順（combat.md 2 章）・停止・向き・致命の中身。今は安全な既定値を返す。

@warning_ignore_start("unused_parameter", "unused_signal")

signal died(actor: ActorBase)
signal hit_received(hit: HitData, result: HitResult)

@export var actor_id: StringName  ## assets と data の名前。例 &"risen_folk"
@export var faction: Defs.Faction = Defs.Faction.NEUTRAL
@export var lock_height: float = 1.2


func is_alive() -> bool:
	return true


func receive_hit(hit: HitData) -> HitResult:
	var result := HitResult.new()
	result.target = self
	return result


func get_lock_point() -> Vector3:
	return global_position + Vector3.UP * lock_height


## 水平。長さ 1。
func get_facing() -> Vector3:
	var forward := -global_basis.z
	forward.y = 0.0
	return forward.normalized() if forward.length_squared() > 0.0001 else Vector3.FORWARD


func turn_toward(direction: Vector3, degrees_per_sec: float, delta: float) -> void:
	pass


## 動きとアニメーションだけを止める。Engine.time_scale は使わない。
func freeze(seconds: float) -> void:
	pass


func is_frozen() -> bool:
	return false


func on_parried(by: ActorBase) -> void:
	pass


func get_critical_kind(attacker: ActorBase) -> Defs.CriticalKind:
	return Defs.CriticalKind.NONE


func begin_critical(attacker: ActorBase, kind: Defs.CriticalKind, damage: float) -> void:
	pass


## Visual が無ければ null。
func get_anim() -> AnimDriver:
	return get_node_or_null(^"Visual") as AnimDriver
