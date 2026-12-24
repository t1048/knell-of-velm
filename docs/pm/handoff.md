# 引き継ぎ書（2026-12-24 19:20 時点）

新しい PL（Claude Code のチャット）がこれを読んで、制作を続ける。前の PL のチャットは、ここで手を離す。

## 0. 最初にすること（この順で）

1. スキル `orchestration` と `pl-playbook` を読む。`pl-playbook` は Orca の案件だが取り込むとディレクターが決めた（D-029）。
2. 読む文書: [README.md](README.md)（体制と 6 章の進め方）→ [decisions.md](decisions.md)（D-001〜D-029）→ [../design/vision.md](../design/vision.md)（方針の正本）→ [../spec.md](../spec.md) 5 章（作業ボード）。
3. 動いているワーカーを引き取る: `"$ORCA_CLI_COMMAND" orchestration run-use --id run_7017818f4bf4`。続けて `worker-list --environment local` と `inbox --terminal run:run_7017818f4bf4 --limit 10` を見て、前の PL が受け取っていない報告があれば処理する。
4. 下の 3 章の TODO を上から進める。

## 1. 今の状態

- 作品: 「沈鐘のヴェルム ― KNELL OF VELM」。Godot 4.8・GDScript のソウルライク。**コントローラー対応は必須**（ディレクターの条件）。初見 60〜90 分。
- 作業場所: `D:/Document/repo/knell-of-velm`（main に直接コミット、push なし）。C への控えは、コミットのたびに自動（post-commit）と `sh _tmp_specs/backup.sh`。
- 作業ボード: 全 135 行のうち 74 行が済。岸（区域 A）は始まりからガルム撃破・鐘 A まで遊べる。街（区域 B）は地形だけ。墓所（C）・大鐘楼（D）・結末はこれから。
- 試遊用のコピー: `C:/Users/kento/KnellPlaytest`（`PLAY.bat` ほか）。更新は `pwsh -File _tmp_specs/playtest.ps1`（Godot の順番待ちがあるので、バックグラウンドで動かす）。
- Claude の週間枠は 22:00 にリセット。Antigravity（Gemini）は余裕がある。Muse・Cursor の CLI はこの PC に無い。

## 2. 動いているワーカー（3 本。上限 3 本 = D-011）

| 行 | dispatch | 内容 | 依頼書 | 終わったら |
|---|---|---|---|---|
| INP-2・UI-6 | `ctx_f152fe033ba3` | 設定の保存、設定・割り当て・切断の画面 | `_tmp_specs/ui6.md` | UI-5 → GATE-1 へ |
| CHR-13 | `ctx_50386c4bafbd` | 大鉈と動き 5、外套（D-027） | `_tmp_specs/chr13.md` | CHR-14 へ |
| ENM-5 | `ctx_4aa4e026bd55` | 鐘割り | `_tmp_specs/enm5.md` | PLY-7 へ（CHR-14 の後）。待つ間は UI-7 か音の線 |

UI-6 には、途中で「測定は区切りへ回す」（D-028）と伝えてある。届いたかは確かめていない。

CHR-18b（鐘割りのクリップ）は受け入れ済み。申し送り: combat.md の `atk_stomp`・`atk_toll` の判定の秒は、実装では一瞬（0.70、1.20）にした。表は直していない（ENM-5 で合わせる）。輪の速さは ENM-5 で決める。c197def の combat.md に ENM-3 の途中の行が一緒に入った（内容はそのまま。ENM-3 の担当には未連絡）。

完了したら毎回: 報告を見る → `python _tmp_specs/board.py done <ID>` → `node D:/Document/repo/agent-ops/scripts/dispatch/dispatch.mjs done --dispatch <ctx> --outcome ok --no-cleanup --note "…"` → `D:/Document/repo/agent-ops/evals/eval-log.md` に 1 件追記（見ていない物を「確かめた」と書かない）→ 次を起動 → 控え。

## 3. TODO（この順）

### 区切り 1: 弔いの岸
1. **UI-5**（ポーズ・所持品・能力・記録）を出す。UI-6 の後。大きな知らせ `ui_banner` と鐘 C の音の高さがぶつかる件（`_tmp_aud4b_report.md`）も入れる。
2. **GATE-1**（確認だけ。直さない）: spec.md 2 章の基準のうち岸で確かめられる物を 1 つずつ動かし、test-report.md の表にする。下の「区切りで確かめること」も見る。
3. **REV-2**（独立レビュー。`antigravity` / `gemini-4-carbon-medium`。依頼書の手本は `_tmp_specs/rev1.md`）。まだ行っていない設計の審査 **DOC-5**（全体設計・戦闘・マップ）も、残りの区域に効く所だけ一緒に見る。
4. **FIX-2**: 2 と 3 とディレクターの感想を、PL が 1 つにまとめて直す。
5. 試遊の版を更新して渡す（確かめてほしい点は 3 つ以内）。

### 区切り 2: 沈み街と塩の墓所（1 と並行してよい製造）
- B の線（Blender。いちばん長い列なので空けない）: CHR-13（大鉈。**主人公の外套を 1 段暗くする D-027 もここ**）→ CHR-14 → CHR-16 → CHR-17 → CHR-19 → CHR-20 → KIT-4 → CHR-21〜23 → KIT-5
- G の線（Godot）: ENM-5 → PLY-7 → UI-7 → NPC-2（**トルクの小屋の移動 D-026 と、話す間に主人公の剣先が人を向かない直し**を含む。小屋は (12.5, 27)・戸は西向きなら見通しが通ると WLD-8 が確認）→ FX-2 の残り → WLD-9 → WLD-10 → ENM-4 → WLD-11 → BOS-3 → WLD-12 → WLD-13
- 音の線: AUD-5 → AUD-5b → AUD-6 → AUD-6b
- その後 GATE-2 → REV-3 → FIX-3 → 試遊

### 区切り 3: 大鐘楼と結末
- 作業ボードの M4。結末の流れは story.md 9 章、4 音目は結末まで鳴らさない（D-014）。ボスの体力は D-023 のとおり、確認の時に勝率と時間を見て決める。

### 区切り 4: 納品
- OPT-1・POL-1・POL-2・REL-1・REL-2・REV-5・DOC-6。**Godot 4.8 stable .NET 版の書き出しテンプレートが、この PC に無い**（REL-1 で導入。公式からの取得）。exe が単体で起動することまで確かめる。

### 区切りで確かめること（ここまでに溜まった物）
- 実機のコントローラーでの操作と振動。Alt+Tab で自動ポーズが開くか。
- 1 コマの時間: 岸は 95% が 12.6〜16.2 ms の回と、16.7 ms を超える回がある（`_tmp_wld7_report.md`）。街から岸へ入る瞬間に 147〜205 ms（`_tmp_wld8_report.md`）。空きメモリが少ないときに 80 秒の停止が 1 回、原因は未特定（`_tmp_wld2_report.md`）。
- 網小屋の階段の縁石で止まることがある（32 通り中 6 通り）。
- 保存を読み直した後のエダの会話。始まりから霧までの時間（目標 15〜25 分。見込み 12〜15 分）。
- 鐘割りの技 4 つと死亡を、ENM-5 の後に 1 回ずつ再生して見る。叩きつけの槌は高さ 4.2 m まで上がるので、天井の低い部屋でも見る。
- 兵が倒れるときに鍔か胴が盾を貫く 1〜2 コマ。灯持ち（墓所の姿）の腕の塩が頭巾の前に出る。
- 音はどれも、人の耳でまだ確かめられていない。
- ENM-3（灯持ち）の 6 件: 灯持ち 4 体と火だまり 3 つの 1 コマの時間、兵と組んだとき・柱を使う戦い方の勝率、倒れて灯が消える様子、25 m 以上の遠目、画面の外から投げられたときの納得感、街の霧の中の火（起こし方は `_tmp_enm3_report.md`）。

## 4. ディレクターの返事を待っていること（返事がなくても進めてよい）

- 岸の試遊、鐘・戦い・足音・曲の聴いた感想。
- クレジットの「企画・監督」の名前（今は仮に t1048。END-1 までに要る）。
- `agent-ops/config/model-routing.json` の古い Luna・Terra の行を消してよいか（`orchestrator.mjs` が起動しない原因。**許可が出るまで触らない**。決定ログは手で追記している）。
- D ドライブの別の HDD への移行は「待って」と言われている。**始めない。** 岸も街も D で作っている。

## 5. 決まり（守らないと起きたこと）

- **まとめて作り、区切りで 1 回確かめる。** 作業ごとの確認は「エラーなく開ける」だけ（D-028・D-029）。報告も区切りと、判断が要るときだけにする。1 件ごとの細かい報告は求められていない。
- 起動は `sh _tmp_specs/launch.sh <名前> <kind> "<表示名>" <早,通,遅> <effort> [agent model]`。共通部分（`_common.md`）を足し、件数を入れ、`check-brief.ps1` を通してから起動する。CHR-13 と ENM-5 で使い、正しく動いた。
- 1 依頼 1 時間以内。大きければ行を分ける。形の正は art.md、値の正は combat.md と data/。依頼書で言い換えて食い違わせない（CHR-15 で PL が間違えた）。
- `git add` も `git commit` もパスを名指しする。`-A`・stash・reset は禁止。
- Godot と Blender は PC 全体で各 1 本（ロックを通す）。別のプロジェクト（daigaku-campus）の Blender が動いていることがある。起動前にメモリのコミット量を見る（上限 約 20 GB）。
- 画像は自分で開いて見る。静止画を動きの確認と書かない。
- 物語の真相は、ディレクターが試遊で楽しめるように、報告で明かさない。
