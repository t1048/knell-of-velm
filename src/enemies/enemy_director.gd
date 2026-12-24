class_name EnemyDirector
extends Node
## 同時に攻める数を絞る（architecture.md 5.2、combat.md 12 章）。区域に 1 つ置く。
# STUB: ENM-1 … 今は全員に攻撃を許す。

@warning_ignore_start("unused_parameter")


func request_attack(enemy: EnemyBase) -> bool:
	return true


func release_attack(enemy: EnemyBase) -> void:
	pass
