class_name AmbienceZone
extends Area3D
## 部屋ごとの音: 環境音・曲・3D の音に付く響き・屋内のこもり（audio.md 5.3・6.4）。
## 重なる所では、後から入った物が効く。出たら、まだ中にいる物へ戻る。区域名の表示は region_entered を UI が聞く。

const TRIGGER_LAYER := 1 << 7
const PLAYER_LAYER := 1 << 2

@export var room: StringName = &"small"  ## data/audio_mix.json の rooms
@export var indoor: bool = false  ## 天井があり、外の環境音がこもる
@export var changes_place: bool = false  ## true なら、下の環境音と曲に替える。false なら区域のまま
@export var ambience: StringName
@export var music: StringName  ## 空なら曲なし（境の通路）


func _init() -> void:
	collision_layer = TRIGGER_LAYER
	collision_mask = PLAYER_LAYER
	monitorable = false


func _ready() -> void:
	body_entered.connect(_on_body_entered)
	body_exited.connect(_on_body_exited)
	tree_exiting.connect(func() -> void: AudioManager.leave_zone(self))


func _on_body_entered(body: Node3D) -> void:
	if body is Player:
		AudioManager.enter_zone(self)


func _on_body_exited(body: Node3D) -> void:
	if body is Player:
		AudioManager.leave_zone(self)
