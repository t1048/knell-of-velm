class_name MixData
extends DataRow
## 音の混ぜ方の値。data/audio_mix.json の mix（audio.md 3・5・6 章）。

const REQUIRED: Array[String] = ["reach", "holds", "releases"]

var reach: Dictionary[StringName, Vector2] = {}  ## 置き方 → unit_size、max_distance（m）
var holds: Dictionary[StringName, Vector2] = {}  ## 続いている間ずっと下げる: 曲 dB、環境音 dB
var releases: Dictionary[StringName, float] = {}  ## 上が終わってから戻す秒
var pause_cutoff: float = 700.0  ## ポーズの間の低域通過 Hz
var indoor_cutoff: float = 900.0
var indoor_db: float = -3.0
var wall_db: float = -6.0  ## 壁の向こうの敵の音
var wall_cutoff: float = 1500.0
var cue_offscreen_db: float = 3.0  ## 画面の外からの合図
var under_hurt_db: float = -4.0  ## 被弾の小鐘に重ねる、当たった音
var under_break_db: float = -6.0  ## 崩れの鐘に重ねる、当たった音
var crowd_db: float = -4.0  ## 敵が振りかぶる間の、気配と足音
var enemy_step_db: float = -6.0
var enemy_step_pitch: float = 0.9
var giant_height: float = 2.0  ## 身長がこれ以上の敵は step_giant を重ねる m
var parry_chain_time: float = 12.0  ## 同じ相手への受け流しが続いたとみなす秒
var echo_delay: float = 0.25  ## 倒してから残響の音まで
var pull_delay: float = 0.7  ## 致命の刺しから抜きまで
var shot_distance: Vector2 = Vector2(8.0, 20.0)  ## 時々鳴る音を置く、主人公からの距離 m
var far_bells: Array[Vector2] = []  ## 打ち直した鐘の数（1 から）→ 遠い鐘の間隔 秒
var far_bell_step: float = 2.4  ## 遠い鐘どうしの間 秒
var far_bell_hush: float = 6.0  ## 3 つ鳴った後、ほかの時々鳴る音も止める秒
var victory_hush: float = 8.0  ## ボスを倒した後、時々鳴る音と遠い鐘を止める秒
var phase_wait: float = 5.0  ## ボスの段階の変わり目で、次の層が入るまでの秒
var phase_waits: Dictionary[StringName, float] = {}  ## ボスごとの phase_wait。無ければ上の値


static func from_dict(row_id: StringName, source: Dictionary) -> MixData:
	var data := MixData.new()
	data.read(row_id, source, REQUIRED)
	return data
