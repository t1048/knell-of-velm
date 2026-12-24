class_name PlayerDefense
extends Node
## 主人公の守り: 盾の構え、受けた攻撃への反応の選び方（combat.md 3・5・7 章）。Player の子。
## 命中の結果（防いだ・受け流した・当たった）を決めるのは ActorBase。動きは states/ の各状態。

enum Stagger { LIGHT, HEAVY, DOWN }  ## よろけの強さ: 軽・重・倒れ

var _player: Player
var _stamina: Stamina
var _poise: Poise
var _machine: StateMachine

@onready var _tuning := DataDB.get_player()


func setup(player: Player) -> void:
	_player = player
	_stamina = player.get_node(^"Stamina")
	_poise = player.get_node(^"Poise")
	_machine = player.get_node(^"StateMachine")
	player.hit_received.connect(_on_hit_received)


## 物理の刻みごとに、状態が決まった後に 1 回。
func update(state: PlayerState) -> void:
	var guard_scale := DataDB.get_growth().stamina_guard_scale if state.is_guarding() else 1.0
	_stamina.set_regen_scale(guard_scale * _player.get_arts().get_regen_mult())
	_player.get_looks().show_guard(state.shows_guard())


func recover_poise() -> void:
	_poise.restore_full()


## 死亡は died で Player が受ける。
func _on_hit_received(hit: HitData, result: HitResult) -> void:
	match result.outcome:
		Defs.Outcome.PARRIED:
			_player.get_current_state().note_parried()
		Defs.Outcome.BLOCKED:
			_machine.force(Player.GUARD_HIT, {"hit": hit})
		Defs.Outcome.GUARD_BROKEN:
			_player.get_input().clear_buffer()
			_machine.force(Player.GUARD_BREAK, {"hit": hit})
		Defs.Outcome.HIT:
			_stagger(hit, result)
		Defs.Outcome.KILLED:
			_player.get_motor().start_shove(hit.direction, _tuning.hurt_heavy_push)


## 体幹が残れば軽、尽きれば重、尽きたうえに重い技なら倒れる。
## 体幹を削らない攻撃（火だまりなど）と、踏ん張りが残っている間は、動きを止めない。
func _stagger(hit: HitData, result: HitResult) -> void:
	if hit.poise_damage <= 0.0 or _poise.get_armor() > 0.0:
		return
	var kind := Stagger.LIGHT
	if result.poise_broken:
		kind = Stagger.DOWN if hit.poise_damage >= _tuning.knockdown_poise else Stagger.HEAVY
	if _player.get_current_state().resists(kind):
		return
	if _player.get_state() != Player.HURT:
		_player.get_input().clear_buffer()
	_machine.force(Player.HURT, {"kind": kind, "hit": hit})
