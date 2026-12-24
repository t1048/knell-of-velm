class_name FeelData
extends DataRow
## 手応え 1 種類。data/feel.json（combat.md 11 章）。

var stop: float = 0.0  ## 停止の秒。技の hit_stop と比べて長いほうを使う
var shake: Vector2 = Vector2.ZERO  ## カメラの揺れ [強さ 0〜1, 秒]
var rumble: Vector2 = Vector2.ZERO  ## 振動 [弱いモーター, 強いモーター] 0〜1
var rumble_time: float = 0.0  ## 振動の秒
var veil: float = 0.0  ## 画面の縁が暗くなる強さ 0〜1（被弾と死亡）
var effects: Array[StringName] = []  ## 出す効果の ID（Fx）
var size: float = 1.0  ## 効果の大きさ


static func from_dict(row_id: StringName, source: Dictionary) -> FeelData:
	var data := FeelData.new()
	data.read(row_id, source, ["effects"])
	return data
