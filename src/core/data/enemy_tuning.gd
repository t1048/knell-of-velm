class_name EnemyTuning
extends DataRow
## 全部の敵に共通の値。data/enemies.json の common（combat.md 12 章）。種類ごとの値は EnemyData。

const REQUIRED: Array[String] = [
	"attack_limit", "attack_gap", "offscreen_wait", "approach_range", "approach_time", "wait_ring", "spread_angle",
	"alert_time", "notice_sight", "notice_hear", "notice_close", "see_interval", "memory_time", "search_time",
	"return_notice", "ledge_distance", "charge_distance", "separation", "acceleration", "deceleration",
	"push_light", "push_heavy", "critical_down", "pace_spread", "voice_interval", "rest_range",
	"flinch_reset", "flinch_counter_delay", "hit_twitch_angle", "hit_twitch_times",
	"counter_alone", "counter_alone_range", "break_mult",
]

# 同時に攻める数（EnemyDirector）
var attack_limit: int = 2  ## 同時に攻める数
var attack_gap: float = 0.6  ## 誰かが技を始めてから、別の敵が始めるまでの最短 秒
var offscreen_wait: float = 1.5  ## 画面の外の敵の、待つ時間の倍率
var approach_range: float = 4.5  ## この距離まで来たら、攻める順番を取る m
var approach_time: float = 4.0  ## 順番を取ってから技を出せないまま持てる秒
var wait_ring: Vector2 = Vector2(2.6, 3.8)  ## 順番を待つ敵の間合い m。keep_distance と比べて遠いほう
var spread_angle: float = 60.0  ## 囲むとき、隣の敵との間に空ける角度。相手から見た度

# 感知
var alert_time: float = 0.5  ## 気づいて止まっている秒
var notice_sight: Vector2 = Vector2(0.15, 0.6)  ## 見え続けて気づくまでの秒。x = 目の前、y = 視界の端の距離
var notice_hear: float = 0.25  ## 走りを聴き続けて気づくまでの秒
var notice_close: float = 1.0  ## hear_walk の中に居続けて気づくまでの秒（背後も）
var see_interval: float = 0.1  ## 視線を調べる間隔 秒
var memory_time: float = 0.6  ## 見えなくなっても、居場所が分かっている秒
var search_time: float = 3.0  ## 最後に見た所で探す秒
var return_notice: float = 0.6  ## 持ち場へ戻る間に気づき直すのは、追う限界のこの割合より近いときだけ

# 動き
var ledge_distance: float = 0.6  ## 落ちる場所の、これだけ手前で止まる m
var charge_distance: float = 3.0  ## 前進がこれ以上の技は突進とみなし、縁で止まらない m
var separation: float = 1.1  ## 仲間とこれより近いと離れる m
var acceleration: float = 9.0  ## m/s²
var deceleration: float = 14.0  ## m/s²
var push_light: Vector2 = Vector2(0.25, 0.14)  ## ひるみで押される [距離 m, 秒]
var push_heavy: Vector2 = Vector2(0.6, 0.25)  ## 重い攻撃・崩れ・死亡
var flinch_reset: float = 2.0  ## 当てられない時間がこれだけ続くと、連続ひるみの回数を数え直す 秒
var flinch_counter_delay: float = 0.0  ## ひるみ上限に達してから打ち返しを始めるまでの間 秒
var hit_twitch_angle: float = 12.0  ## ひるまない被弾で上体が傾く角度（胸と頭の合計）度
var hit_twitch_times: Vector2 = Vector2(0.05, 0.18)  ## 上体の揺れの [行き 秒, 戻り 秒]
var counter_alone: bool = false  ## true の時、1 対 1 の雑魚だけひるみ上限と打ち返しを効かせる（複数戦は上限なし）
var counter_alone_range: float = 10.0  ## counter_alone が true の時、同じ相手を狙うほかの敵を数える距離（相手から m）
var break_mult: float = 1.0  ## 雑魚が体幹の崩れで大よろけしている間に受けるダメージの倍率（既定 1.0）
var critical_down: float = 1.0  ## 致命に耐えた敵が、倒れてから起き始めるまでの秒
var pace_spread: float = 0.1  ## 個体ごとの速さの違い。0.1 = ±10%

var voice_interval: Vector2 = Vector2(6.0, 12.0)  ## 気づいていない敵の気配の音の間隔 秒
var rest_range: Vector2 = Vector2(27.0, 32.0)  ## 気づいていない敵は、主人公が y より遠いと休み、x より近いと起きる m


static func from_dict(id: StringName, source: Dictionary) -> EnemyTuning:
	var tuning := EnemyTuning.new()
	tuning.read(id, source, REQUIRED)
	return tuning
