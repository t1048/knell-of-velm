class_name FootstepPlayer
extends Node3D
## 足音 = 床の音 1 つ + 足の音 1 つ（audio.md 3.2）。床は材質（衝突体の meta「surface」）、足は「だれの足か」で選ぶ。
## 体の子として CombatSounds が 1 つ付ける。

const FLOOR_MASK := 0b11  ## world と world_low
const LIFT := 0.5
const DEPTH := 1.0
const DEFAULT := "stone"
const WATER := "water"
const GEAR := &"step_gear"  ## 主人公。真鍮の鳴りはここだけにある
const BOOT := &"step_boot"
const GIANT := &"step_giant"
const WADE := &"step_wade"  ## 大型が浅瀬を割る。step_water の代わり
const FEET: Dictionary[StringName, StringName] = {&"folk": &"step_bare", &"bearer": &"step_robe"}  ## データの voice → 足。無ければ革靴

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
	var floor_id := StringName("step_" + surface)
	var enemy := _actor as EnemyBase
	if enemy == null:
		AudioManager.play_sfx_at(floor_id, at)
		if _actor is Player:
			AudioManager.play_sfx_at(GEAR, at)
		return
	var foot := _get_foot(enemy)
	if foot == GIANT and surface == WATER:
		AudioManager.play_sfx_at(WADE, at)
	else:
		var mix := AudioManager.get_mix()
		AudioManager.play_step(floor_id, at, mix.enemy_step_db, mix.enemy_step_pitch)
	AudioManager.play_sfx_at(foot, at)


## 大きな体は重い足。人の大きさなら、敵の種類で分ける。
func _get_foot(enemy: EnemyBase) -> StringName:
	var data := enemy.get_enemy_data()
	if enemy is BossBase or data.height >= AudioManager.get_mix().giant_height:
		return GIANT
	return FEET.get(data.voice, BOOT)
