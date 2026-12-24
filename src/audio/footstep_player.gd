class_name FootstepPlayer
extends Node3D
## 足音。足もとの床の材質（衝突体の meta「surface」）で音を選ぶ。体の子として CombatSounds が 1 つ付ける。

const FLOOR_MASK := 0b11  ## world と world_low
const LIFT := 0.5
const DEPTH := 1.0
const DEFAULT := "stone"

var _actor: ActorBase


func setup(actor: ActorBase) -> void:
	_actor = actor


func step(_foot: StringName) -> void:
	var from := global_position + Vector3.UP * LIFT
	var query := PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * DEPTH, FLOOR_MASK, [_actor.get_rid()])
	var ground := get_world_3d().direct_space_state.intersect_ray(query)
	if ground.is_empty():
		return
	var at: Vector3 = ground["position"] + Vector3.UP * 0.1
	var surface := str((ground["collider"] as Object).get_meta(&"surface", DEFAULT))
	var id := StringName("step_" + surface)
	var mix := AudioManager.get_mix()
	var enemy := _actor as EnemyBase
	if enemy == null:
		AudioManager.play_sfx_at(id, at)
		return
	AudioManager.play_step(id, at, mix.enemy_step_db, mix.enemy_step_pitch)
	if enemy is BossBase or enemy.get_enemy_data().height >= mix.giant_height:
		AudioManager.play_step(&"step_giant", at, 0.0, 1.0)
