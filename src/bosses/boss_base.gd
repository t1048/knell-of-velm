class_name BossBase
extends EnemyBase
## ボスの基礎（architecture.md 5.3）。固有の技は src/bosses/<ID>/<ID>_moves.gd。
# STUB: BOS-1 … 今は動かず、安全な既定値を返す。

@warning_ignore_start("unused_parameter", "unused_signal")

signal phase_changed(phase: int)


func _init() -> void:
	_data = BossData.new()


## 登場の演出 → 戦闘。
func start_fight(player: Player) -> void:
	pass


## プレイヤーの死亡。最初の状態へ。
func abort_fight() -> void:
	pass


## 1 から数える。
func get_phase() -> int:
	return 1


## setup に BossData 以外を渡していたら null。
func get_boss_data() -> BossData:
	return get_enemy_data() as BossData
