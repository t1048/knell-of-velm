class_name PlayerState
extends ActorState
## 主人公の状態の土台。1 刻みに decide（次へ移るかの判断）→ physics_update（動き）の順で 1 回ずつ呼ばれる。
## 判断を先にするので、移った状態はその刻みから動き、体の時計とクリップの時計がそろう。

var player: Player:
	get:
		return actor as Player

@onready var tuning := DataDB.get_player()


func decide() -> void:
	pass


func is_invulnerable() -> bool:
	return false


## 攻撃が何も起こさないか（鐘を打った後など）。
func is_untouchable() -> bool:
	return false


## 盾が効いているか。
func is_guarding() -> bool:
	return false


## 上半身に盾の構えを重ねるか。盾が効いていても、全身のクリップの間は重ねない。
func shows_guard() -> bool:
	return is_guarding()


## 今の動きを、kind のよろけで止めさせないか。ダメージは受ける。
func resists(_kind: PlayerDefense.Stagger) -> bool:
	return false


## 受け流しの受付中なら、受け流せる角度（正面からの片側の度）。外なら負。
func get_parry_angle() -> float:
	return -1.0


## 受け流しに成功した。
func note_parried() -> void:
	pass


## ひざまずいて、次の動きを待っているか。
func is_kneeling() -> bool:
	return false


## ひざまずくのをやめて立つ。ほかの状態では何もしない。
func stand_up() -> void:
	pass
