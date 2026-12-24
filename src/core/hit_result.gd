class_name HitResult
extends RefCounted
## 命中の結果。受けた側が作って返す（architecture.md 4.2）。

var outcome: Defs.Outcome = Defs.Outcome.NONE
var damage_dealt: float
var poise_broken: bool  ## 受けた後の体幹が 0
var just_broken: bool  ## この 1 回で体幹が 0 になった（崩れている間の追撃では false）
var target: ActorBase
