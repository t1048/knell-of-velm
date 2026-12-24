class_name CameraTuning
extends DataRow
## カメラとロックオンの値。data/camera.json（combat.md 10 章）。
## 角度は度。上下は、見上げるほうが正。「〜_time」のうち追いかける物は、ならす強さ（大きいほど遅れる）。

## 位置
var distance: float = 4.2  ## 注視点からの距離 m
var height: float = 1.55  ## 注視点の、足元からの高さ m
var fov: float = 65.0  ## 縦の視野角
var home_pitch: float = -12.0  ## 背後へ戻したときの上下の角度
var pitch_limit: Vector2 = Vector2(-55.0, 65.0)  ## x = 見下ろす限度、y = 見上げる限度

## 追従。遅れは「速さ × 時間」で、max を超えない
var follow_time: float = 0.07  ## 水平 秒
var follow_max: float = 0.6  ## 水平の遅れの上限 m
var rise_time: float = 0.2  ## 高さ 秒。階段の揺れをならす
var rise_max: float = 0.9
var range_time: float = 0.3  ## 通常とロックオンの間の、距離・注視点の高さ・視野角の移り変わり 秒

## 操作
var stick_speed: Vector2 = Vector2(190.0, 130.0)  ## 倒し切ったときの 横・縦 度/秒
var stick_curve: float = 1.6  ## 傾きの何乗で効かせるか
var stick_ramp: Vector2 = Vector2(0.12, 0.06)  ## x = 全速になるまで、y = 全速から止まるまでの秒
var mouse_speed: float = 0.12  ## 度/px

## 背後へ戻す
var auto_delay: float = 2.0  ## 視点の入力がこれだけなければ、走っている間に背後へ回る
var auto_speed: float = 40.0  ## その速さの上限 度/秒
var auto_min_speed: float = 3.0  ## これより遅い移動では回らない m/s
var recenter_time: float = 0.12  ## 相手のいないロックオンで背後へ戻す
var recenter_speed: float = 540.0  ## その上限 度/秒

## 壁よけ
var probe_radius: float = 0.25  ## 後ろを探る球の半径 m
var min_distance: float = 0.9  ## これより近づくときは、下がる代わりに頭の上へ逃がす m
var return_delay: float = 0.15  ## 壁が離れてから戻り始めるまで。階段や柱の並びで前後に揺れないため
var return_time: float = 0.35  ## 戻り終わるまで
var foresee_time: float = 0.3  ## これだけ先の壁を見て、前もって近づき始める
var glide_speed: float = 20.0  ## 行きたい所が急に離れたとき、体の動きのほかにカメラが動ける速さ m/s。60 fps で 1 コマ 0.33 m
var near_rise: float = 0.42  ## 頭の上へ逃がす高さの上限 m
var near_tilt: float = 24.0  ## そのとき見下ろす角度
var fade_distance: Vector2 = Vector2(0.7, 1.3)  ## 主人公が、x でいちばん薄く、y で元の濃さ
var fade_alpha: float = 0.5  ## いちばん薄いときの濃さ

## 揺れ。strength 1 のときの大きさ
var shake_angle: float = 2.5
var shake_offset: float = 0.05  ## m
var shake_rate: float = 18.0  ## 1 秒に揺れる回数

## ロックオン中のカメラ（ボスの距離は BossPhaseData.camera_distance）
var lock_distance: float = 4.6
var lock_boss_fov: float = 68.0
var lock_height_ratio: float = 0.35  ## 注視点の高さを相手へ寄せる割合。0.35 = 主人公寄り 65%
var lock_height_shift: float = 1.0  ## 寄せる量の上限 m
var lock_height: float = 2.2  ## 注視点の、足元からの高さ m。高くして、相手の足もとを主人公の兜の上に見せる
var lock_pitch: float = -22.0  ## 相手が同じ高さのとき
var lock_low_pitch: float = -16.0  ## 天井が低く、上げられない所での lock_pitch。高さは height になる
var lock_pitch_ratio: float = 0.5  ## 相手を見上げる・見下ろす角度の、どれだけカメラを傾けるか
var lock_pitch_limit: Vector2 = Vector2(-35.0, 35.0)
var lock_turn_time: float = 0.15
var lock_turn_speed: float = 240.0  ## 相手へ向き直る速さの上限 度/秒
var lock_near: Vector2 = Vector2(0.6, 1.8)  ## 相手が x まで近いと lock_near_speed、y から先は lock_turn_speed まで m
var lock_near_speed: float = 100.0  ## 近い相手へ向き直る速さの上限 度/秒

## 致命の間
var critical_distance: float = 3.0  ## 注視点からの距離 m
var critical_fov: float = 56.0
var critical_angle: float = 70.0  ## 真後ろと真正面からこの角度の中にいれば、横へ回り込んで刃を見せる
var critical_shift: float = 0.45  ## 注視点を相手の側へ寄せる m
var critical_time: float = 0.28  ## 寄るとき・戻るときの、ならす強さ 秒

## 相手の選び方と、外れる規則
var lock_range: float = 18.0
var lock_angle: float = 40.0  ## 画面の中央からの角度
var lock_center_weight: float = 0.7  ## 選ぶ点数のうち、画面の中央に近いことの割合。残りは距離の近さ
var lock_lose_range: float = 24.0
var lock_lose_time: float = 2.0  ## 続けて遮られると外れる秒
var lock_next_range: float = 10.0  ## 相手が倒れたとき、この距離の中の別の相手へ移る
var lock_switch_angle: float = 75.0  ## 左右の切替で選べる、画面の中央からの横の角度
var lock_switch_interval: float = 0.25  ## 切り替えてから、次を受けるまでの秒
var lock_stick: Vector2 = Vector2(0.4, 0.7)  ## 右スティック。x 未満へ戻すまで次を受けず、y 以上で切り替える
var lock_mouse: Vector2 = Vector2(30.0, 90.0)  ## マウスの lock_mouse_time の間の移動 px。x と y の意味は同じ
var lock_mouse_time: float = 0.12


## 全部のキーが必須（書き忘れを見つけるため）。
static func from_dict(id: StringName, source: Dictionary) -> CameraTuning:
	var data := CameraTuning.new()
	var required: Array[String] = []
	required.assign(data.get_keys())
	data.read(id, source, required)
	return data
