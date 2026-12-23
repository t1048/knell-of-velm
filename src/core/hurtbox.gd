class_name Hurtbox
extends Area3D
## 攻撃を受ける範囲。命中の計算はせず、receiver.receive_hit へ渡す（architecture.md 4.2）。
## レイヤーはシーンで player_hurt か enemy_hurt にする。

signal hit_taken(hit: HitData, result: HitResult)

@export var receiver: Node  ## ActorBase、または receive_hit を持つ壊れる物


func _ready() -> void:
	# 調べられる側なので、自分からは何も探さない。
	monitoring = false
	collision_mask = 0


func take_hit(hit: HitData) -> HitResult:
	var result: HitResult = null
	if is_instance_valid(receiver) and receiver.has_method(&"receive_hit"):
		result = receiver.call(&"receive_hit", hit) as HitResult
	if result == null:
		return HitResult.new()
	hit_taken.emit(hit, result)
	return result
