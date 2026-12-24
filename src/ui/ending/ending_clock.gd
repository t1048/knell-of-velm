class_name EndingClock
extends RefCounted
## 結末の時計。0.0 = 曲の頭（一つ目の音）。曲が始まるまでは自分で進み、始まった後は、曲の耳に届いている所に合わせる。
## 曲の位置は音の区切りごとに小刻みに揺れるので、画面の時計は滑らかに進め、ずれを少しずつ寄せる。戻ることは無い。

const LONGEST := 0.1  ## 始まる前、1 コマで進む秒の上限。重いコマで画を飛ばさない
const JUMP := 0.10  ## これより遅れたら、寄せずに合わせる（コマが落ちた後）
const PULL := 6.0  ## ずれを寄せる速さ（1 秒あたりの割合）

var time: float = 0.0

var _data: EndingData
var _playing: bool = false
var _tied: bool = false  ## 曲の位置を 1 度でも読めた


func _init(data: EndingData) -> void:
	_data = data
	time = data.starts


func is_playing() -> bool:
	return _playing


## 毎フレーム 1 回。
func advance(delta: float) -> void:
	if not _playing:
		time += minf(delta, LONGEST)
		# 鳴らしてから耳に届くまでの分だけ、早く頼む
		if time + AudioServer.get_output_latency() + AudioServer.get_time_to_next_mix() >= 0.0:
			_start()
		return
	var heard := AudioManager.get_music_time()
	var next := time + delta
	if is_finite(heard):
		var gap := heard - next
		next += gap if gap > JUMP or not _tied else gap * minf(PULL * delta, 1.0)  # 鳴り始めは、すぐ合わせる
		_tied = true
	time = maxf(next, time)


## 途中へ跳ぶ（確認用）。
func seek(seconds: float) -> void:
	time = seconds
	if seconds >= 0.0:
		if not _playing:
			_start()
		AudioManager.seek_music(seconds)


## 今の時計と、耳に届いている曲とのずれ 秒（確認用）。測れなければ 0。
func get_gap() -> float:
	var heard := AudioManager.get_music_time()
	return time - heard if _playing and is_finite(heard) else 0.0


func _start() -> void:
	_playing = true
	if _data.layer != 0:
		AudioManager.set_music_layer(_data.layer, 0.0)
	AudioManager.play_music(_data.music, 0.0)
