class_name HitboxGroup
extends Node
## 判定をまとめて出す組（両手の技など）。Hitboxes の下に、判定と並べて置く。技の hitbox にこのノード名を書く。
## どれか 1 つが当たったら、その振りではほかの判定も止める（同じ振りで 2 回当てない）。

@export var members: Array[Hitbox] = []


func _ready() -> void:
	for hitbox: Hitbox in members:
		hitbox.touched.connect(_on_touched.bind(hitbox))


func begin(hit: HitData) -> void:
	for hitbox: Hitbox in members:
		hitbox.begin(hit)


func end() -> void:
	for hitbox: Hitbox in members:
		hitbox.end()


## 1 つだけで出している技（hand_r など）でも呼ばれるが、ほかは出ていないので何も起きない。
func _on_touched(_target: Hurtbox, _position: Vector3, from: Hitbox) -> void:
	for hitbox: Hitbox in members:
		if hitbox != from:
			hitbox.end()
