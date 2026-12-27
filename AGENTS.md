# 作業者向けの手引き（沈鐘のヴェルム）

この文書は、どの作業者（モデル・セッション）も最初に読む。スキル `godot-game-dev` の既定と食い違えば、この文書が優先。

## 1. 読む順

1. [docs/design/vision.md](docs/design/vision.md) — 方針の正本（全部）
2. この文書（全部）
3. [docs/spec.md](docs/spec.md) — 自分の行（5 章）と、関係する受け入れ基準（2 章）
4. [docs/design/architecture.md](docs/design/architecture.md) — 1〜3 章と、自分の部品の節。データを触るなら 9 章、制作なら 12 章
5. [docs/design/combat.md](docs/design/combat.md) — 戦闘・敵・ボス・カメラ・技の動きに触れる人だけ、該当する章
6. 制作の人は `docs/design/characters.md`（形・骨格・取り込み・敵を足す手順）と `docs/design/animation.md`（動きの作り方）、ほかの設計書は spec.md 6 章の目次から

Godot を使う前にスキル `godot-game-dev` の `SKILL.md` を読む。

## 2. 環境

| 物 | 値 |
|---|---|
| リポジトリ = Godot のプロジェクト | `D:/Document/repo/knell-of-velm` |
| Godot | 4.8 stable（.NET 版。C# は使わない）`D:\Tool\Godot_v4.8-stable_mono_win64\Godot_v4.8-stable_mono_win64_console.exe` |
| Blender | 5.3 `D:\Program Files\Blender Foundation\Blender 5.3\blender.exe` |
| Python の部品 | リポジトリ直下の `.venv`（`uv venv` と `uv pip install`）。PC 全体へは入れない |
| 書き出しテンプレート | `%APPDATA%/Godot/export_templates/4.8.stable.mono`（公式。Windows x86_64 の分だけ。2026-12-25） |

## 3. コマンド（PowerShell）

```powershell
$env:GODOT_BIN = 'D:\Tool\Godot_v4.8-stable_mono_win64\Godot_v4.8-stable_mono_win64_console.exe'
$skill = 'C:/Users/kento/.claude/skills/godot-game-dev'
$proj  = 'D:/Document/repo/knell-of-velm'

# 取り込み（初回、素材の追加・変更、class_name の追加のたびに。ほかの確認より先）
& "$skill/scripts/godot.ps1" --path $proj --import *> "$proj/_tmp_import.log"; $LASTEXITCODE
python "$skill/scripts/scan_godot_log.py" "$proj/_tmp_import.log"; $LASTEXITCODE

# 起動の確認（自動で終わる。約 5 秒）。タイトル。区域は '--' --level=sample_a などを足す
# 区域は裏で読むので、コマ数が少ないと LOADING のまま終わる。ログに「Game: PLAYING」があることも見る
& "$skill/scripts/godot.ps1" --path $proj --quit-after 600 *> "$proj/_tmp_boot.log"; $LASTEXITCODE
python "$skill/scripts/scan_godot_log.py" "$proj/_tmp_boot.log"; $LASTEXITCODE

# exe の書き出し（取り込み → 書き出し → 中身の点検。空いていれば 1〜2 分。エディターの窓が 40 秒ほど出る）
python tools/release/export.py; $LASTEXITCODE                 # build/KnellOfVelm/
# exe の確認（リポジトリの外の、日本語と空白のフォルダへ写す。保存は空のフォルダに分ける。窓が出る）
python tools/release/check_exe.py plain; $LASTEXITCODE         # ふつうに起動して題まで。約 25 秒
python tools/release/check_exe.py; $LASTEXITCODE               # 4 区域・店・設定・続きから・結末の始まり。約 2 分

# Blender（同時に 1 本）
& 'D:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --background --python <script.py>

# 遊ぶ（人が使う。窓が出る）
& 'D:\Tool\Godot_v4.8-stable_mono_win64\Godot_v4.8-stable_mono_win64.exe' --path $proj
```

- **「開ける」の合格**: 取り込みと起動の両方で終了コード 0、かつログの走査も 0。起動の確認は `project.godot` とメインシーンができてから使える（CORE-1 の後）。
- 起動で読まれるのは、起動時に使うスクリプトだけ。新しい `.gd` を足したら、それを使うシーンを開く引数（`'--' --level=test_room`）でも確かめる。
- 所要時間（2026-12-24、CORE-1 の実測。ロックの待ちを除く）: 取り込み 12〜16 秒、起動（`--quit-after 5`）1 秒未満。素材が増えると取り込みは延びる。
- 全 `.gd` が読み込めるかは `--script res://compile_check.gd` で確かめる（最後の行 `Scripts: N, failures: 0` と終了コード 0）。

## 4. 排他と並行

- 同時に動くワーカーは 2 本まで。Godot は PC 全体で 1 本、Blender も 1 本。Godot は必ず `godot.ps1` を通す（排他ロック付き）。ロックのファイルは消さない。
- 遅いコマンドは早く終わるように組む。互いに依存しないもの（ファイルの検査、画像の後処理、音の合成）は 1 回の呼び出しで並行に走らせる。検査を省いて縮めない。
- 自作の確認スクリプトは 1 分程度で終わるようにし、必ず時間制限を付ける。
- バックグラウンドの完了通知を待ってターンを終えない。自分で完了まで確かめる。

## 5. 持ち分と Git

- 変更してよいのは、自分の行の「持ち分」のフォルダだけ。`project.godot`・`default_bus_layout.tres`・`export_presets.cfg` は CORE・AUD-1・REL だけが触る。必要になったら報告に書く。
- `git add` はファイル名を名指しする。`git commit` もパスを名指しする（`git commit -m "…" -- <パス>`。パスなしのコミットは、隣のワーカーが登録中の物を巻き込む）。**`git add -A`、`git add .`、`stash`、`reset`、`checkout` による破棄は禁止**（隣のワーカーの作業が消える）。
- `index.lock` で失敗したら、数秒待って再試行する。ロックを消さない。
- この PC は過去に突然落ちている。区切りごとにコミットする。日本語の 1 行と、末尾に `Co-Authored-By: <自分のモデル名> <noreply@anthropic.com>`（別の会社のモデルなら自分の名前）。
- 長く残すブランチは `main`（公開・納品した版）と `develop`（統合先）の 2 本だけ。本体のフォルダは `develop` を開く。作業は `develop` から `t1048/<名>` を切り、`develop` へ取り込んだらすぐ消す（ローカルもリモートも）。`main` に直接コミットしない。`main` へは、公開・納品の節目に `develop` からだけ入れる。
- コミットしたら `git push` まで行う（ローカルとリモートを一致させる。force push は禁止）。`.gd.uid` と `.import` は、対応するファイルと一緒にコミットする。
- 確認用の一時ファイルは、直下に散らかさず `_tmp/<行 ID>/` にまとめる（Git に入らない）。行を受け入れたら、PL が報告書だけ `_tmp_old/reports/` へ移し、残りを消す。3 章の固定名のログ（毎回上書き）は直下でよい。画像は `docs/screenshots/<行 ID>/` に置く（Git に入らない）。

## 6. 作り方の決まり

- 部品どうしの約束は architecture.md の署名が正。変えたいときは 13 章の手順。
- 数値と文言は `data/`。コードに書かない。静的型付け。1 ファイル約 400 行まで。
- 第三者のモデル・アニメーション・音・画像・書体を入れない。すべて自作する。
- 自動テスト（run.gd・単体・変異・踏破・性能測定）は書かない・回さない（ディレクターの今の方針）。「開ける」ことだけを確かめる。
- 暖色は灯鐘・火・危険な攻撃だけ。人型は顔を見せない。用語は vision.md 3 章の表記。

## 7. 落とし穴

- `class_name` を足した直後は、`--import` を通すまでほかのファイルから見えない（`Could not find type`）。
- autoload に同じ名前の `class_name` を付けると読み込めない。
- Godot の親クラスにある名前（`name`、`Area3D` の `priority` など）を変数にすると読み込めない。
- `Shift + 左クリック` は `attack_light` も反応する。強攻撃を先に調べる。
- 体を瞬間移動させたら `reset_physics_interpolation()`。忘れると、画面を横切る残像になる。
- `.glb` の中のモデルは +Z、体は −Z が前。回すのは `Visual` だけ。
- `freeze()` は体だけ。`Engine.time_scale` を触らない（音と UI まで止まる）。
- `--quit` は取り込みをしない。メインシーンがない状態で `--quit` すると終わらない。`--quit-after` を使う。
- PowerShell のログは `*>` で保存する。`>` では ERROR が入らない。スクリプトへの引数は `'--'` を引用符で囲む。
- 列挙の名前に Godot のクラス名（`Window` など）を使うと読み込めない。
- 使い捨ての確認シーンは、構文エラーだと自分の時間制限まで届かず、ロックを持ったまま残る。必ず `--quit-after <フレーム数>` を付ける。`--fixed-fps 60` も付けると、実時間を待たずに終わる。
- JSON の数は小数で返る。個数やレベルは `int()` で受ける。
- 終了の前に `AudioManager.stop_all()`。再生したまま終わるとリークのエラーが出る。
- プロジェクトのルートに置いた画像は Godot が取り込む。画像は `docs/screenshots/`（`.gdignore` あり。CORE-1 が置く）へ。
- 窓を出す確認シーンは、`main.tscn` を足す前に `World/CameraRig/Input` の `capture_mouse` を false にする。しないと、遊んでいる間の扱いになり、この PC を使っている人のマウスの矢印を奪う。
- `free()` されたノードを持つ変数は `== null` が true になる。「相手が消えた」を見分けるには、いたことを別の変数に覚えて `is_instance_valid()` で調べる。
- `_draw()` の中で `load()` した画像を変数に持たずに描くと、描く前に解放されて白い四角になる。メンバー変数に持つ。
- PowerShell で `$a = if (…) { @('--headless') }` は文字列に戻り、`@a` で 1 文字ずつ渡る（窓が出てしまう）。`[string[]]$a = …` と型を付ける。

- 体の `_physics_process` の途中で自分の `process_mode` を止めると、物理の空間から外れた体を動かして `Parameter "space" is null` になる。別のノードから止める（敵は `EnemyDirector`）。
- ナビのメッシュの `cell_size` が地図の既定（0.25）と違うとエラーになる。`EnemyDirector` が合わせるので、区域には必ず置く。地形を変えたら `tools/world/bake_nav.gd` で焼き直す。
- `class_name` のクラスに `static func get_path` を作ると、外からは `Script.get_path` が呼ばれて `Expected 0 argument(s)` になる。`Resource`・`Script` にある名前は static 関数に使わない。
- 遮る形（`ArrayOccluder3D`・`BoxOccluder3D` など）を場面に保存しない。区域は裏のスレッドで組むので、本体での片付けと重なると ID が壊れて落ちる。`RoomOccluder` のように、木に入ってから作る。
- 変数の初めの値で `Node.new()` をしない（`var _a := MeshInstance3D.new()`）。裏で組んで使わずに捨てた区域で、木に入らないまま残って漏れる。`_ready` で作る。
- 境の通路や区域の入れ替えで消えた敵を持ち続けない。`is_instance_valid()` で調べる。

- シェーダーの乱数に `fract(sin(dot(…)) * 43758.5)` を使うと、GPU の計算誤差がマス目の境でずれ、薄い四角の段が見える。整数で混ぜる（手本 `src/ui/title/title_mist.gdshader`）。
- 確認の場面で区域が開くのを待つときは、コマ数でなく実時間で待つ。画面なしの `--fixed-fps` では、裏読みが終わる前に何百コマも進む。

- 区域の場面から読まれるスクリプトで、シェーダーなどを `preload` しない。裏のスレッドで初めて読まれると、終了時に `ObjectDB instance was leaked` が 1 個出る。`_ready` で `load` する（手本 `src/world/objects/bell_wave.gd`）。
- `Area3D` の `body_entered` の中で、当たりのある物を木に足したり消したりしない。`call_deferred` で後回しにする（手本 `src/world/objects/kill_zone.gd`）。
- 倒れた敵は当たりの層が消えるので、領域の中にいても `body_exited` が来る。

- `process_mode` で止めた体を戻すと、物理（Jolt）は初めの 1 刻みだけ、止めた場所にあるものとして数える。先に動かしても同じで、前にいた領域が `body_entered` を出す。戻す時は `collision_layer` を 0 にし、2 刻み待って戻す（手本 `Game._place_player`）。
- 強制終了で保存を確かめるときは、外から `taskkill /F` で落とし、「保存していないので戻らない」対照を必ず 1 件入れる。確認用のスクリプトが普通に終わると、終了時の保存が走り、自動保存の証拠と取り違える。

- 扉の所の敵の道を `NavigationLink3D` でつなぐと、口の途中で道を引き直すたびに始めの点へ戻ろうとして、敵が行き来する。小さな面を足してつなぐ（手本 `WorldPart.add_passage`）。
- 動く床（`AnimatableBody3D`）に乗った体は、床の 1 刻み前の動きで運ばれる。床の見た目も 1 刻み遅らせないと、足が沈むか浮く（手本 `src/world/objects/lift.gd`）。
- `Array[float]` の変数へ `[a, b] if 条件 else [b, a]` を入れると、型の無い配列になって実行時に落ちる。`if` を分けて書く。
- 同じ区域への `Game.go_to` は、区域を作り直さない。扉や拾い物が保存から戻るかは、題へ戻るか別の起動で確かめる。

- 確認の場面が構文エラーになると、`--quit-after` が大きいほど長くロックを握り、ほかのワーカーを待たせる。起動した側でログを見張り、`Parse Error` か 100 秒で自分のプロセスを止める。
- `_tmp*` のフォルダに `class_name` の付いた写しを置かない。ほかのワーカーの実行が `Could not parse global class` で落ちる。
- `ImmediateMesh` は、頂点を 1 つも足さずに `surface_end` を呼ぶと ERROR になる。描く物があるかを先に見る。

- `class_name` のあるファイルの写しを、`_tmp` のフォルダも含めてプロジェクトの中に `.gd` で置かない。取り込みで `hides a global script class` になり、全員のゲームが動かなくなる。写しは `.txt` にする。
- カメラは主人公の 4 m 後ろにあり、見えない壁（`arena_wall`）や霧を抜ける。体を止めるだけの幕は、カメラが外へ出たときの見え方も確かめる（手本 `fog_gate.gd` の `_is_seen_from_outside`）。
- 敵の技の選び方を変えたら、相手との間を 0.3 m 刻みで変えて 60 秒ずつ記録する。「届く技が 1 つも無い間合い」があると、そこで固まる（ボスで、1.7 m だけ動かなくなった）。

- 敵のいない部屋（拠点 A-e など、部屋の表の `"nav": false`）にはナビの面が無い。確認の場面で主人公を歩かせるとき、ナビの道だけに頼ると手前で止まる。
- 操作を奪わない板（`ReadBoard`）を閉じたボタンは、`PlayerInput` にも届く。`ignore_until_released` で、離すまで捨てる。
- ロックを待つ間も、ログには `Waiting for Godot lock` が出る。確認の時間切れは、`Acquired Godot lock` が出てから数える。ログの大きさで数えると、待っている間に自分を止めてしまう。
- 見本の区域（`sample_a`・`sample_b`）には灯鐘の本体が無く、印だけがある。灯鐘を使う確認は `a_shore` と `test_room` で行う。
- 窓を出す撮影は `--disable-vsync` を付けると、`--fixed-fps` のまま早く終わる。

- 区域の `WorldEnvironment` は、読み込みのときに `LevelSky` が引き取る。区域の木を探しても無い。今の霧や空は `get_world_3d().environment` で取り、一時的に変えたら、途中で抜ける道（飛ばす・やり直す・区域を離れる）の全部で戻す（手本 `src/bosses/garum/garum_moves.gd`）。
- 1 行のラムダの後に `;` で文を続けると、その文もラムダの中になる。後ろの文は行を分ける。

- 排他のかかった Godot を途中で止めるときは、**Godot のプロセスだけ**を止める。`godot_lock.py` ごと `taskkill /T` すると、ロックのファイルに古い PID が残る。さらに、起動した PowerShell が `Start-Process -PassThru` のハンドルを持っている間は「持ち主が生きている」と見なされ、全員が待たされる（ENM-2 で約 9 分）。
- GDScript で `if a: x; if b: y` と 1 行に並べると、次の行の `elif`・`else` は内側の `if` に付く。操作役のような確認用のコードでも行を分ける。

- 画面なしの確認の場面は、区域を読み終える前に `--quit-after 9000` へ届いて、何も試さず終了 0 になる（カメラの漏れの ERROR も 1 件出る）。`--quit-after` は 20 万にして、実時間の制限（70 秒）を場面の側に入れ、最後の記録の行が出たことを見る。
- `AnimDriver` の姿勢に後から骨の角度を足す部品があるとき、`set_frozen` で止めると足した分が毎刻み積もる。`play_loop(動き, 0.0)` で止める（手本 `src/npc/npc.gd`）。

- 描画ありの通しの撮影は、遊びの 200 秒で実時間 170 秒を超え、ロックを塞ぐ。区間で分け、1 回を 75 秒の制限に収める（手本 `docs/screenshots/wld6/scripts/pilot.gd` の「始める段」と「終える部屋」）。
- 敵を寄せる確認で、壁越しの相手を「見えている」ことにし続けると、敵が待つ間合いで足踏みして、固まったように見える。見失う処理はそのまま動かす。

- 部品のメッシュの名前を `_wheel`・`_col`・`_vehicle` などで終わらせると、Godot が取り込みで別の種類のノードに変え、名前も変わって探せなくなる。`.glb.import` の `nodes/use_name_suffixes` を false にする（手本 `tide_gate_4.glb.import`）。
- 屋内の部屋は、隣でない屋外からは描かれない。離れた所から建物が消えて見えたら、部屋の表の `facades` に入れる（`src/world/levels/README.md`）。

- 遊んでいる間に `Shape3D.get_debug_mesh()` を呼ばない。描画のメッシュを作るので 1 回 15〜26 ms 止まる（剣を振るたびに起きていた）。大きさは形の数から計算する。
- 1 コマの測定は、ほかのワーカーの Blender や Python と重なると 1.5〜2 倍になる。GPU の時間・刻みの処理・描く準備を分けて記録し、2 回以上測って比べる（手本 `docs/screenshots/wld7/scripts/perf.gd`）。
- シェーダーの varying は、`vertex()` から呼んだ関数の中では代入できない（`Varying may not be assigned`）。`vertex()` に直接書く。
- `RENDER_VIDEO_MEM_USED` は、エンジンが確保したままの領域も数え、題を通ると約 90 MB 増える。区域の使用量は `RENDERING_INFO_TEXTURE_MEM_USED` と `BUFFER_MEM_USED` の合計で見る。

- 体の中に置いた光源（提灯など）に影を付けると、持ち主自身の影で光がほとんど外へ出ない。持ち主のメッシュを別の描画の層だけに置き、`shadow_caster_mask` から外す（手本 `src/fx/fire_light.gd`）。
- 撃つ道の確認を体の中心から行うと、柱の隣に立った敵の弾が、手もとで柱に当たり続ける。実際に放す所から、弾の太さの幅で調べる（手本 `bearer_brain.gd`）。

- `Vector2`・`Vector3` の中の数は単精度。範囲や歩を入れて計算すると、1.2 が 1.2000000477 になり、`==` で端の値や始めの値と合わない。最後に `snappedf(値, 0.001)` で落とす（手本 `Settings.fit`）。

- 体のような重なった形を `GeometryInstance3D.transparency` だけで薄くすると、奥や内側の面が見える。深さだけを書く面を先に描く（手本 `src/player/thin_look.gd`）。
- 初めて使う描き方は、その瞬間に準備で 1 コマ 40〜120 ms 止まることがある。暗転の間に、見えない濃さで 1 度描いておく（手本 `PlayerVisual.set_transparency` の `WARM_FRAMES`）。
- 動かしている途中の体を消すときは、先に `Tween.kill()` する。止めないと、無くなった体を毎コマ触って SCRIPT ERROR が続く（手本 `boss_arena.gd` の `_remove_body`）。

- 確認の場面でボスの体を `queue_free()` すると、後の休息・復帰で `BossArena.reset` が無くなった体を触り、Godot ごと落ちる。倒した後を試すときは、印を立ててから区域を読み直す（`Game.get_loader().unload()` → `Game.go_to`）。
- 先の動きを読む処理（壁よけの先読みなど）に、ならした位置の速さだけを使うと、向きを変えた直後に 4 コマほど遅れる。体の今の速さでも読む（手本 `src/camera/camera_boom.gd`）。

- `ResourceLoader.load_threaded_request` で頼んだ物は、使わなくなっても必ず `load_threaded_get` で受け取る。受け取らずに終わると `ObjectDB instances were leaked` が出る（手本 `PlayerVisual._take_weapon`）。

- 倒れた体と同じ所に、当たりのある物（像など）を置くと、体が横へ押し出されてずれる。`add_collision_exception_with` でぶつからなくする（手本 `boss_arena.gd` の `_place_relic`）。
- 撃破の演出の間に、ボスの体は先に消える。演出のコードから体を触るときは `is_instance_valid()` で見て、場所は覚えておいた値を使う（手本 `boss_scene_player.gd` の `_boss_at`）。

- 境の通路の扉は、印が立っても近づくまで閉じたままで、離れると閉じる。離れた所から開いた姿を見せたり、開けたままにしたりするときは `RegionGate.keep_open` を使う（手本 `src/world/objects/gate_reveal.gd`）。

- `_init` で `set_physics_process(false)` や `set_process(false)` をしても、木に入る時に Godot が自動で入れ直す。`_ready` で切る（イゼルの塩片が、放つ前から飛ぶ処理をして落ちた。手本 `src/bosses/izel/salt_spikes.gd`）。
- 描き方の準備で止まる時間は、2 回目の起動から短く見える（グラフィックのドライバが覚える）。初回を測るときは、環境変数 `LOCALAPPDATA` を空のフォルダに向けて起動する。

- 敵の視界（14 m・110 度）は、胸壁と瓦礫では切れず、口の向こうや上の階も見る。隣の部屋の敵が戦いに加わったら、向きか位置で切る。見通す点の数は計算で出せる（手本 `docs/screenshots/wld12/scripts/probe.gd.txt` の `cross`）。
- 確認の外側の時間制限（`timeout`）に、ロックの待ちを含めない。待っている間に自分で打ち切り、記録が空になる。

- 影つきの `OmniLight3D` は 6 面を描き直す。部屋ごとに 1 束の部品は、少し触れるだけで部屋いっぱい数えられ、提灯 1 つで三角形が約 20 万増えた。床と屋根は `FireLight.SHELL_LAYER` に置いて外す。
- 止めた敵の前で三角形を数えると、灯の影が使い回されて少なく出ることがある。毎コマ少し動かして数える（手本 `docs/screenshots/wld10/scripts/view.txt` の `live`）。
- 色の測定は、流れる雲の影で L* が 6 ほど揺れる。材質の `cloud_shade` を 0 にした値も並べる。

- 影つきの点光源は 6 面を描き、部屋ごとに束ねた部品は面のたびに束ごと数えられる。2 つ灯すと墓所で 60 万三角形増えた。`omni_shadow_mode` を半球 2 枚にすると半分になる（手本 `src/fx/fire_lights.gd`）。
- `--check-only` は autoload の名前を知らず、`Identifier not found: Game` で必ず失敗する。構文だけを見るなら `Parse Error` の有無で判定する。
- 起動が急に `Parse Error` になったら、まず自分の変更かを `git diff` で見る。並行する担当が `class_name` を足した直後（取り込みの前）は、全員の起動が止まる。先方の取り込みを待つ。

- 確認の場面で効果を撮るときは、背後のカメラでも撮る。主人公の正面で起きる事（残響の流れ込み・刃の光）は、体に隠れてほとんど見えない。肩ごしに回り込ませる（手本 `src/fx/echo_motes.gd` の `bend`）。

- 壁に当たった体の `velocity` は、`move_and_slide` の後では壁に沿った分だけになっている。次の刻みの速さをそこから進む向きで読み直すと、斜めの壁で毎刻み遅くなる。押す速さは別に覚える（手本 `src/player/states/dodge.gd` の `_pace`）。
- 落ちて死んだ敵を戻すと、物理が落ちた場所で 1 度数え、`KillZone` がもう一度倒す。置き直した直後の `kill()` は捨てる（手本 `enemy_base.gd` の `_placed`）。
- 確認の場面で `for …: if A: break; 文` と 1 行に書くと、後ろの文は `if` の中になり、何も動かない。行を分ける。

- 円い壁（`rings`）の板の幅がちょうどだと、継ぎ目から月の光が筋になって漏れ、床に白い線が出る。`"wide": 1.05` を書く。
- 上下に重なる部屋は、箱が触れるだけで「隣」とみなされ、床の向こうまで描く。部屋の表の `blind` で外す。床や天井の角が隣の部屋の中へ出ていないかも、このとき見つかる。
- 落下死の領域は、低い階の部屋まで届いていないかを、部屋の範囲と突き合わせる（大鐘楼で、外壁の領域が下の武具庫に掛かっていた）。

- 確認の場面で敵を `free()` しても、`LevelRoot.reset_actors` が作り直す。前の部屋の敵を「倒したこと」にするのは、戻した後に毎回行う（気づかずに、4 体多い相手と戦わせて全敗した）。
- 敵の向きは、部屋の点を見通す数と、隣の敵と戦う時に加わる割合を計算してから決める。1 回 2 秒で済む（手本 `docs/screenshots/wld15a/scripts/see.gd.txt`）。

- 区域の三角形は、灯鐘を**灯してから**測る。灯鐘の影 1 つで、参道だけで 32 万増えた（灯す前の値だけを見て、上限の内と判断していた）。
- 区域の `_ready` の時には、`Lights/WorldEnvironment` はもう `LevelSky` に外されている。始めの空気は、書き出しの値で渡す（手本 `tower_air.gd` の `first`）。

- 先に 1 度描いておいても、使い終わって誰もシェーダーを持っていないと捨てられ、次に出る時にまた 1 コマ約 90 ms 止まる。使う側が持ち続ける（手本 `src/bosses/oldren/oldren_toll.gd` の `_held`）。初回の測定では、`LOCALAPPDATA` を空のフォルダに向けないと見つからない。
- 回避はボタンを**離した時**に出る。操作役に避けさせるときは、押している刻みの分だけ早く押す。遅れを数えないと、技が避けられないように見える（BOS-5）。

- `propagate_call` の中では、その木に物を足せない（`Parent node is busy setting up children`）。`find_children` で集めてから呼ぶ（手本 `ending_stage.gd` の `_call_all`）。
- 画面を曲に合わせるとき、`play` の直後の再生位置は当てにならない。位置が 0 を超えるまでは自分の時計で進め、読めた最初のコマですぐ合わせる（手本 `src/ui/ending/ending_clock.gd`）。曲は先に読む（読まないと 45 ms 止まる）。
- 初めて出す字は、字の用意で 50〜140 ms 止まる。止まると困る画面では、暗い間に見えない濃さで全部描いておく（手本 `ending_screen.gd` の `_ink_all`）。
- 子の `_ready` は親と後ろの兄弟より先に動く。場面の中のほかの物の骨やメッシュを使うなら、`owner.ready` を待つ（手本 `src/world/ending/ending_rope.gd`）。

- 区域に置く部品が、`_ready` で名前からモデルや画像を `load` すると、入れ替えの瞬間に本体のスレッドがディスクを待つ（ふだん 10〜40 ms、ディスクが混むと 1 秒）。`LevelRoot.get_later_files` に足して裏で読み、区域がある間は持っておく。持たないと、置くたびに読み直す（敵 1 体ごとに `.glb` を読んでいた）。
- 遊びの途中で材質の `disable_fog`・`transparency`・`emission_enabled` などを切り替えると、別のシェーダーになり、その瞬間に 30〜60 ms 止まる。同じ体のほかの面と描き方が同じ材質を別に作り、差し替える（手本 `bearer_lamp.gd` の `_swap`）。コードで写した材質は、使う体がいなくなるとシェーダーごと消えて次に作り直すので、`Fx.keep_look` に渡しておく。差し替えられなければ、暗転の間に 1 度描く（手本 `fire_shell.gd`）。
- 区域やボスで使う新しいシェーダーを作ったら、`src/world/level_warm.gd` の表に足す。足さないと、その PC で初めて描く瞬間に 0.1〜1 秒止まる。自分の PC では 2 回目から出ないので、気づけない。シェーダーを直した直後の 1 回も同じ理由で止まるので、測定は 2 回目から使う。
- `docs/screenshots/` は大きい。`docs/` を丸ごと検索すると数分ディスクを占有し、ほかの担当の測定も狂う（実際に 1 コマ 1.1 秒になった）。`docs/design` か `*.md` に絞る。

- 霧の壁（`FogGate`）は、奥の大きな物の形を透かす。いつもの視点だけで「見えない」と判断しない。隠す物だけを明るい色で塗り、俯仰を 10 度刻みで変えて画素を数える。見える所での対照も取る（手本 `docs/screenshots/wld15b/scripts/look.gd.txt` の `hide_`）。
- カメラが切り替わる演出では、数コマかけて薄くする物が、切り替わった直後だけ画面を塞ぐ。カメラの跳びを見て、すぐ終わりの値にする（手本 `fog_gate.gd` の `_is_cut`）。

- 画像の無い物は、霧と夜の中では「霞んだ影絵」に見え、撮影の確認を通ってしまう（鎖の塔）。撮影の場面で、スキルの `missing_look.gd` の `paint(root)` を呼んでピンクに塗るか、面の中の明るさのばらつきを測る（無地は 0.0、石壁は 5 以上。手本 `docs/screenshots/kit6/scripts/near.py`）。
- シェーダーで描く細い線（目地・瓦の段）は、1 画素の幅でならし、画素より細かくなる前に平均へ溶かす。しないと、遠くでちらつく。石ごとに画像をずらすときは `textureGrad` に元の微分を渡す（渡さないと、石の境に線が出る。手本 `assets/world/shared/kit_far_stone.gdshaderinc`）。
- 色の付いた霧の色から物の色を作り、その上に画像を重ねると、そこだけ色が鮮やかになる。先に灰色へ寄せる（手本 `FarScenery.tint`）。

- 同じモデルの動き（`Animation`）は全部の体で共有で、値を書くと、木にいる体へ知らせが飛ぶ。裏のスレッドで組む体からも書くので、同じ値なら書かない（`AnimDriver.setup`。書いていた間は `The caller thread can't call … emit_signalp()` が出た）。
- 結末の画を途中から撮るときは、前の画で始まる合図（振り向きなど）が出ない。その合図より前の秒から流す（`docs/screenshots/end1b/scripts/shots.gd.txt` の `秒>秒`）。

- **書き出しでだけ、場面に書いた値が消える。** Godot 4.8 は、`.tscn` をバイナリに直すとき、スクリプトの `@export var …: Packed…Array` の値を、エラーも出さずに捨てる（炉が橙 1 色・敵の着せ方・結末の部屋。45 か所）。`project.godot` の `export/convert_text_resources_to_binary=false` で避けている。戻さない。`export.py` の点検（「落ちた物」）が 0 であることを見る。
- 書き出しは、変換済みの場面を `.godot/exported` から使い回す。設定を変えたら、消してから書き出す（`export.py` は毎回消す）。
- AMD のドライバの控えは exe の名前ごとにあり、`LOCALAPPDATA` を変えても空にならない。exe の初回を測るときは、使ったことのない名前に変える（`check_exe.py timing`）。
- コードで `res://` の JSON を直に読む物を足したら、`export_presets.cfg` の `include_filter` に入っているかを見る。エディターでは読めて、exe でだけ読めない。

- 裏のスレッドで区域やモデルを組む仕事は、同時に 1 つだけにする（`LevelLoader` が順番に始める）。動きや材質は共有なので、2 つのスレッドで同じモデルを `AnimDriver.setup` すると、エラーも出さずに 0xC0000005 で落ちる（BUG-009）。裏で組む物を足すときは、別の `WorkerThreadPool` の仕事を作らず、`LevelLoad` の段に入れる。
- 復帰や灯鐘の移動の暗転の間も、区域の `_physics_process` は動き、主人公の体は前の場所にある。体の位置を見て何かを始める部品は、`LevelLoader.is_settled()` を先に見る（手本 `region_gate.gd` の `_update_load`）。

- 月の影は、`directional_shadow_max_distance` より遠くには落ちない。広い屋内では、奥の壁に月の光がそのまま当たって明るく見える。部屋の奥行きより短くしない（`LevelQuality` の `moon_reach`）。

- カメラが体を囲む箱の中に入ると、エンジンは距離を 0 とみなし、いちばん細かい形を選ぶ。`lod_bias` は効かない。主人公の影が灯 2 つで 12 万三角形になっていた。粗い形を固定したメッシュを使う（手本 `src/fx/coarse_shadow.gd`）。
- コードで写した材質の `emission_enabled`・`disable_fog` などの新しい組み合わせは、置いた瞬間に 45〜65 ms 止まる。`PIPELINE_COMPILATIONS_*` には出ない。`src/fx/look_warm.gd` に足す。
- `_ready` で作る板の頂点の形（UV2 の有無など）が、同じシェーダーのほかの物と違うと、描き方を 1 つ余分に作り 30〜130 ms 止まる。UV2 は使わなくても入れる（手本 `clock_face.gd`）。
- ふだん使わない当たりの調べ方（`get_rest_info`・`intersect_shape`）は、起動して初めての 1 回だけ 10〜45 ms 掛かることがある。暗転の間に 1 度使う（手本 `camera_glide.gd` の `_warm_up`）。
- 1 コマの測定では、CPU の使用率と空きメモリも一緒に記録する。3 案件が同時に動くと、同じ版でも 20 → 100 ms になる（手本 `docs/screenshots/opt1b/scripts/run.py`）。

- 確認の場面で、部品を `var _x := Node.new()` で持つノード（`LevelLoader` など）に `set_script` すると、差し替える前の部品が持ち主を失い、終了時に漏れとして出る（`LevelLoader` なら 4 個）。製品の漏れと決める前に、差し替えないで比べる。
- 確認でロックオンした相手を消すと、10 m 以内の次の相手へ自動で移る。その後に押すと外れるので、「掛からない」と取り違える。押す前に `release()` し、`is_locked()` が false なことを見る。

（新しく踏んだものは、原因と対策を 1 行で足す）

## 8. 質問と報告

- 質問は `orca orchestration ask`。選択肢の質問画面は使わない（PL に届かない）。迷って止まるより、vision.md 2 章の柱の順で決め、報告に書く。
- 完了は `worker_done` を 1 回。TODO の番号ごとに 済・未・一部 と根拠（パス、終了コード、コミット）、「未実装・失敗・スキップ」の欄（なければ「なし」）。
- 見ていないものは「未確認」。静止画を動きの確認として書かない。過去の結果を今回の結果として書かない。
