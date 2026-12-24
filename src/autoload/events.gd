extends Node
## 事実を知らせるシグナルだけ（architecture.md 8.1）。状態も処理も持たない。命令には使わない。

@warning_ignore_start("unused_signal")

signal player_spawned(player: Player)
signal player_died(position: Vector3)
signal hit_landed(hit: HitData, result: HitResult)
signal critical_landed(attacker: ActorBase, target: ActorBase, kind: Defs.CriticalKind)  ## 刺さり切った
signal critical_pulled(attacker: ActorBase, target: ActorBase, kind: Defs.CriticalKind)  ## 刃が抜けた
signal enemy_died(enemy: EnemyBase, echoes: int)
signal boss_started(boss: BossBase)
signal boss_phase_changed(boss: BossBase, phase: int)
signal boss_ended(boss_id: StringName, defeated: bool)
signal lock_target_changed(target: ActorBase)
signal echoes_changed(total: int, delta: int)
signal echo_pool_changed(exists: bool)
signal heal_charges_changed(current: int, maximum: int)
signal weapon_changed(weapon_id: StringName)
signal art_changed(art_id: StringName)
signal item_gained(item_id: StringName, count: int)
signal bell_lit(bell_id: StringName)
signal bell_rested(bell_id: StringName)
signal flag_changed(flag_id: StringName, value: bool)
signal region_entered(region_id: StringName)
signal interact_target_changed(target: Interactable)
signal ending_started(ending_id: StringName)
