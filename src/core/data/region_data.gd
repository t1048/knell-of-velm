class_name RegionData
extends DataRow
## 区域 1 つ。data/regions.json（倍率は combat.md 12 章）。ボスには倍率を掛けない。

const REQUIRED: Array[String] = [
	"name", "scene", "music", "health_mult", "attack_mult", "echo_mult",
]

var name: String  ## 画面に出す区域名
var scene: String  ## LevelRoot のシーンのパス（res://…）
var music: StringName  ## 曲 ID
var ambience: StringName  ## 環境音 ID。空なら無し
var health_mult: float = 1.0
var attack_mult: float = 1.0
var echo_mult: float = 1.0
var start_marker: StringName  ## 灯鐘を打つ前の開始点（Markers の下の名前）。初めの区域だけ
var bells: Dictionary[StringName, String] = {}  ## 灯鐘 ID → 移動の画面に出す名前


static func from_dict(id: StringName, source: Dictionary) -> RegionData:
	var data := RegionData.new()
	data.read(id, source, REQUIRED)
	return data
