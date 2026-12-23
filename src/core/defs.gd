class_name Defs
extends RefCounted
## 全員が使う列挙（architecture.md 4.1）。

enum Faction { PLAYER, ENEMY, NEUTRAL }
enum DamageType { PHYSICAL, RESONANCE, FIRE }
enum Outcome { NONE, HIT, BLOCKED, GUARD_BROKEN, PARRIED, EVADED, KILLED }
enum HitWeight { LIGHT, HEAVY, KNOCKDOWN }
enum CriticalKind { NONE, FRONT, BACK }
enum Surface { STONE, WATER, SAND, WOOD, METAL }
enum Stat { VITALITY, ENDURANCE, STRENGTH, RESONANCE }  ## 生命・持久・筋力・共鳴
