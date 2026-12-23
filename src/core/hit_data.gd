class_name HitData
extends RefCounted
## 命中 1 回の中身。攻撃側が作り、Hurtbox.take_hit へ渡す（architecture.md 4.2）。

var attacker: ActorBase
var move_id: StringName
var damage: float  ## 倍率を掛けた後。相手の軽減の前
var damage_type: Defs.DamageType = Defs.DamageType.PHYSICAL
var poise_damage: float
var guard_stamina: float  ## 防いだ側が失うスタミナ（軽減の前）
var weight: Defs.HitWeight = Defs.HitWeight.LIGHT
var direction: Vector3  ## 攻撃側から見た水平の向き。長さ 1
var position: Vector3  ## 当たった点（ワールド）
var guardable: bool = true
var parryable: bool = false
var evadable: bool = true
var hit_stop: float = 0.06
