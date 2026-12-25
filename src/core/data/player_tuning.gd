class_name PlayerTuning
extends DataRow
## 主人公の移動・回避・入力・受け流し・被弾・回復の値。data/player.json（combat.md 3〜7・9 章）。
## 全長はここに書かない（data/moves/player.json のクリップの length）。能力で変わる値は GrowthData。
## 時刻は動きの先頭からの秒、角度は正面からの片側の度。

## 移動の速さ m/s
var walk_speed: float = 1.8
var run_speed: float = 4.6
var sprint_speed: float = 6.4
var lock_forward_speed: float = 4.6  ## ロックオン中の前
var lock_side_speed: float = 4.0
var lock_back_speed: float = 3.4
var guard_speed: float = 2.2
var heal_speed: float = 1.2  ## 澄み水を飲む間
var run_threshold: float = 0.55  ## スティックの傾きがこれ以上で走り
var acceleration: float = 28.0  ## m/s²
var deceleration: float = 36.0
var turn_speed: float = 720.0  ## 度/秒
var attack_turn_speed: float = 240.0  ## 攻撃の予備動作の間（技の track_until まで）

## 重力と落下
var gravity: float = 22.0  ## m/s²
var max_fall_speed: float = 30.0  ## 下向きの速さの上限。正の数
var step_height: float = 0.35  ## 自動で上る段差 m
var slope_angle: float = 46.0  ## 歩ける坂の上限。度
var fall_delay: float = 0.12  ## 足が離れてからこの秒までは地上の扱い。過ぎると fall になり、行動を始められない
var fall_height: Vector2 = Vector2(5.0, 14.0)  ## x = ダメージと land が始まる高さ m、y = 超えたら死亡
var fall_damage: Vector2 = Vector2(0.1, 0.9)  ## fall_height の x と y での、最大体力に対する割合

## 回避。travel は [時刻, 進んだ割合] の並び（間はなめらかにつなぐ）。スティックを離しているときの進み方で、最後は短くすべって止まる
var dodge_invuln: Vector2 = Vector2(0.03, 0.38)
var dodge_repeat_invuln: Vector2 = Vector2(0.03, 0.33)  ## 続けて転がったとき
var dodge_repeat_time: float = 0.8  ## これだけ空けると元の無敵に戻る
var dodge_distance: float = 3.53
var dodge_travel: Array[Vector2] = [Vector2(0.0, 0.0), Vector2(0.292, 0.801), Vector2(0.53, 1.0)]
var dodge_run_at: float = 0.38  ## 進む向きへ倒したままなら、この時刻から走り（歩き）の速さを保ち、足も走りへつなぐ
var dodge_cancel_action: float = 0.5  ## 攻撃・回避・受け流しへ移れる時刻
var dodge_cancel_move: float = 0.58
var backstep_invuln: Vector2 = Vector2(0.02, 0.22)
var backstep_distance: float = 1.84
var backstep_travel: Array[Vector2] = [Vector2(0.0, 0.0), Vector2(0.19, 0.714), Vector2(0.42, 1.0)]
var backstep_run_at: float = 0.27  ## dodge_run_at と同じ
var backstep_cancel_action: float = 0.38
var backstep_cancel_move: float = 0.44

## スタミナの消費（回復は GrowthData、攻撃は技の stamina）
var dodge_stamina: float = 20.0
var backstep_stamina: float = 14.0
var sprint_stamina: float = 11.0  ## 毎秒
var parry_stamina: float = 12.0

## 入力と攻撃
var dodge_tap_time: float = 0.22  ## これより短い押しが回避、長ければダッシュ
var buffer_time: float = 0.25  ## 先行入力を覚える秒
var combo_reset: float = 0.8  ## 空くと 1 段目から
var charge_min: float = 0.4  ## これ以上溜めると charged_mult と charged_poise が効く
var aim_margin: float = 0.9  ## 攻撃を向ける相手を探す距離 = 刃の長さ + 前進 + これ m

## 受け流しと致命（正面の致命が届く距離は EnemyData.critical_range、2 体の間合いは EnemyData.critical_gap）
var parry_window: Vector2 = Vector2(0.08, 0.28)
var parry_angle: float = 60.0
var parry_cancel: float = 0.55  ## 失敗のとき、次へ移れる時刻
var parry_success_cancel: float = 0.3  ## 成功のとき、攻撃できる時刻
var critical_angle: float = 45.0
var critical_face_angle: float = 60.0  ## ロックオンしていない相手は、主人公の正面からこの片側の度までに出る
var critical_height: float = 0.3  ## 2 体の足元の高さの差がこれを超えると出ない m
var critical_align_time: float = 0.3  ## 位置と向きを合わせ終わる時刻
var critical_hit_time: float = 0.55  ## crit_front と crit_back で刺さる時刻
var critical_pull_time: float = 1.24  ## 同じく、刃先が体から抜ける時刻
var critical_mob_cancel: float = 1.3  ## 雑魚への致命で、刃を抜いた後に移動・回避・攻撃へ移れる時刻
var backstab_angle: float = 50.0  ## 相手の真後ろからの片側の度
var backstab_range: float = 1.4

## 被弾
var hurt_cancel_dodge: float = 0.3  ## 軽いよろけから回避できる時刻
var knockdown_poise: float = 60.0  ## 体幹が 0 になった技の体幹ダメージがこれ以上なら倒れる
var knockdown_invuln: float = 1.2  ## 倒れてから無敵が続く秒。切れると同時に回避できる
## 攻撃に押される動き。x = 距離 m、y = 進み切るまでの秒
var hurt_light_push: Vector2 = Vector2(0.15, 0.12)
var hurt_heavy_push: Vector2 = Vector2(0.8, 0.25)
var knockdown_push: Vector2 = Vector2(2.0, 0.42)

## ガード
var guard_hit_cancel: float = 0.2  ## 受けた反動から攻撃・回避・受け流しへ移れる時刻
var guard_push: Vector2 = Vector2(0.25, 0.15)  ## 受けたとき。x と y は上と同じ
var guard_break_push: Vector2 = Vector2(0.7, 0.3)

## 澄み水（量と回復にかかる秒は GrowthData）
var heal_at: float = 0.7  ## 回復が始まり、回数が減る時刻。前に攻撃を受けると中断
var heal_cancel: float = 1.1  ## 回避・移動へ移れる時刻
var heal_vial: Vector2 = Vector2(0.24, 1.08)  ## 小瓶を手に見せる間
var heal_empty_time: float = 0.62  ## 残り 0 で押したとき、口もとまで運んでやめるまでの秒

## 物を使う（物ごとの値は InteractData）
var interact_angle: float = 75.0  ## 主人公の正面から、この片側の度までの物を選ぶ
var interact_speed: float = 2.6  ## 立つ位置へ寄る速さ m/s
var interact_slack: float = 0.12  ## 物に当たって体が届かない分を、見た目だけで埋めてよい距離 m
var interact_limit: float = 0.9  ## この秒で立つ位置に着けなければ、やめる
var interact_fight: Vector2 = Vector2(8.0, 3.0)  ## 気づいた敵が、水平 x m・上下 y m より近くにいる間は、休息と会話ができない


## 全部のキーが必須（書き忘れを見つけるため）。
static func from_dict(id: StringName, source: Dictionary) -> PlayerTuning:
	var data := PlayerTuning.new()
	var required: Array[String] = []
	required.assign(data.get_keys())
	data.read(id, source, required)
	return data
