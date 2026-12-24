class_name ActorState
extends Node
## 状態 1 つ = ファイル 1 つ。ノード名が状態名（architecture.md 4.5）。StateMachine の子に置く。

@warning_ignore_start("unused_parameter")

var actor: ActorBase
var machine: StateMachine


func enter(from: StringName, params: Dictionary) -> void:
	pass


func exit(to: StringName) -> void:
	pass


func physics_update(delta: float) -> void:
	pass


## 今この状態から抜けてよいか。request だけが聞き、force は聞かない。
func allows(to: StringName) -> bool:
	return true
