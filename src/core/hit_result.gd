class_name HitResult
extends RefCounted
## 命中の結果。受けた側が作って返す（architecture.md 4.2）。

var outcome: Defs.Outcome = Defs.Outcome.NONE
var damage_dealt: float
var poise_broken: bool
var target: ActorBase
