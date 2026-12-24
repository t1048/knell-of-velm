extends "res://src/enemies/states/attack.gd"
## 鐘割りの技。振り始めたら、重い攻撃を受けても止まらない。体幹は減り続け、崩れたときだけ止まる（EnemyBase）。


func resists_hurt() -> bool:
	return true
