# 仕様書 ― 沈鐘のヴェルム（KNELL OF VELM）

この文書は入口。方針の正本は [design/vision.md](design/vision.md)。食い違えば vision.md が正。

## 目次

1. 目的
2. 受け入れ基準
3. vision.md との対応表
4. 計画（スコープ・マイルストーン・見積り・品質・リスク・変更管理・報告・調達）
5. 作業ボード
6. 設計書の目次

## 1. 目的

死者を眠らせる鐘が沈黙した水没の王国で、顔のない「鳴らし手」が三つの鐘を打ち直す、三人称視点のソウルライク・アクション RPG を、自作の素材だけで完成させ、Windows の exe で渡す。初見で 60〜90 分。Godot 4.8 製で、すべての画面をコントローラーだけで操作できる。

## 2. 受け入れ基準

確かめ方: **開**= `--import` と起動でエラーが 0 件、**読**= 実装者と別のモデルがコードを読む、**遊**= ディレクターのプレイ、**絵**= 撮影した画像を自分で見る（動きの確認には使わない）、**数**= ファイルや表を数える。今はテストを書かない方針なので、動きと手触りの合否は「遊」で決める。結果は [test-report.md](test-report.md) に書く。

### 2.1 操作（OP）

| ID | 合格の条件 | 確かめ方 |
|---|---|---|
| OP-01 | 左スティックか WASD を押し続ける間、止まらず動き続け、離すと 0.2 秒以内に止まる。斜め・方向転換でも途切れない | 読・遊 |
| OP-02 | スティックの傾きで歩きと走りが分かれる。足が大きく滑らない | 遊 |
| OP-03 | B の短押しで回避（入力した向き、無敵時間あり）、長押しでダッシュ。方向なしは後退 | 読・遊 |
| OP-04 | 軽攻撃の連撃、強攻撃、溜め、走り攻撃、回避後攻撃が出る | 遊 |
| OP-05 | ガード、受け流し → 致命の一撃、背後攻撃が出る | 遊 |
| OP-06 | スタミナが減り、尽きると行動できず、回復する。画面で分かる | 遊 |
| OP-07 | 先行入力 0.25 秒が効き、硬直の打ち消しが [combat.md](design/combat.md) 6 章のとおり | 読・遊 |
| OP-08 | 押してから動き出すまでが遅くない。できない行動は、音か表示で理由が分かる | 遊 |
| OP-09 | 回復、鐘技、鐘技の切替、武器の切替、調べるが、vision.md 5 章の割り当てで動く | 読・遊 |

### 2.2 入力機器（IN）

| ID | 合格の条件 | 確かめ方 |
|---|---|---|
| IN-01 | タイトルから結末まで、全画面をコントローラーだけで操作できる。フォーカスが消えない | 遊 |
| IN-02 | キーボードとマウスだけでも全操作ができる | 遊 |
| IN-03 | 最後に触った機器に合わせて、ボタンの表示が Xbox・PlayStation・キーボードに切り替わる | 読・遊 |
| IN-04 | 割り当てを変えられ、ぶつかりを知らせ、初期に戻せる。再起動後も残る | 読・遊 |
| IN-05 | スティックの遊び・視点感度・上下反転・振動の強さを変えられ、すぐ効く | 遊 |
| IN-06 | プレイ中にコントローラーが外れると自動でポーズし、つなぎ直して続けられる | 遊 |

### 2.3 カメラ（CM）

| ID | 合格の条件 | 確かめ方 |
|---|---|---|
| CM-01 | 背後からの三人称視点。肩越しにならない | 遊・絵 |
| CM-02 | 壁や天井に埋まらず、自動で避ける。急に揺れない | 遊 |
| CM-03 | ロックオンでき、左右の相手に切り替わり、倒す・離れる・隠れると外れるか次へ移る | 遊 |

### 2.4 戦闘（CB）

| ID | 合格の条件 | 確かめ方 |
|---|---|---|
| CB-01 | 敵の全技に、0.45 秒以上の読める予備動作がある | 数・遊 |
| CB-02 | 敵の体幹が崩れ（よろけ）、致命を入れられる | 遊 |
| CB-03 | 命中したとき、一瞬の停止・火花か飛沫・音・カメラの揺れ・振動がそろう | 遊 |
| CB-04 | 通常敵 5 種が、輪郭と行動の両方で見分けられる | 遊・絵 |
| CB-05 | ボス 3 体を倒せる。全技に対処法がある。沈王は 2 段階で、後半に大鐘の衝撃波を使う | 遊 |
| CB-06 | 武器 4 種と盾が、数値だけでなく動きと間合いで違う | 遊 |
| CB-07 | 鐘技 2 種（響撃・清鐘）が使える | 遊 |
| CB-08 | 落下死がある。高い所からの落下でダメージを受ける | 遊 |
| CB-09 | 見えない攻撃・理由の分からない死がない | 遊 |

### 2.5 死亡・成長・保存（DT／GR／SV）

| ID | 合格の条件 | 確かめ方 |
|---|---|---|
| DT-01 | 死ぬと最後の灯鐘へ戻り、敵が復活し、8 秒以内に操作できる。倒したボスは戻らない | 遊 |
| DT-02 | 残響をその場に落とし、触れると回収できる。拾う前にもう一度死ぬと消える | 遊 |
| DT-03 | 落下死でも、届く場所に響き溜まりができる | 遊 |
| GR-01 | 残響で能力 4 種を強化でき、上がる値が強化の前に見える | 遊 |
| GR-02 | 武器を鐘片と残響で +5 まで強化でき、店で売買できる | 遊 |
| GR-03 | 周回しなくても、[combat.md](design/combat.md) 15 章のレベルに近い成長で最後まで進める | 遊 |
| SV-01 | セーブ 3 枠。それぞれ別の進行を保存・再開・消去できる | 遊 |
| SV-02 | 終了して再開すると、残響・所持品・能力・開いた扉・倒したボス・響き溜まりが保たれる | 遊 |
| SV-03 | 壊れたセーブでも落ちず、予備から戻るか「壊れています」と表示する。ほかの枠は無事 | 読・遊 |

### 2.6 世界と物語（WD／ST）

| ID | 合格の条件 | 確かめ方 |
|---|---|---|
| WD-01 | 区域 4 つがあり、A を中心につながる。B は水路と屋根の立体、C は暗所 | 遊 |
| WD-02 | 灯鐘 5（A1、B2、C1、D1）。打つと回復し、敵が戻り、発見した灯鐘どうしで移動できる | 数・遊 |
| WD-03 | 近道 3 つ以上。B・C から拠点へ戻る驚きがある | 数・遊 |
| WD-04 | 拾えるアイテム 25 以上、隠し部屋 3 | 数 |
| WD-05 | 引っかかって抜けられない場所・落ちて戻れない場所がない | 遊 |
| WD-06 | 初見で 60〜90 分 | 遊 |
| ST-01 | NPC 3 人（エダ・トルク・巡礼）と話せ、進行で言葉が変わる | 遊 |
| ST-02 | 結末 2 種（弔鐘・沈黙）の両方に着ける | 遊 |
| ST-03 | 物語が配置・アイテム説明・少ない台詞で伝わる。用語が vision.md 3 章と同じ | 読・遊 |
| ST-04 | 既存作品の名称・設定・マップ・意匠・音に似すぎていない | 読・遊 |
| ST-05 | 導入の床の碑文だけで、基本操作を覚えられる | 遊 |

### 2.7 画面・美術・音（UI／AR／AU）

| ID | 合格の条件 | 確かめ方 |
|---|---|---|
| UI-A1 | タイトルに、作品名・開始・続き・設定・終了が見える | 絵・遊 |
| UI-A2 | 1280×720 と 1920×1080 で文字が欠けず、離れた席から読める。表示は日本語 | 絵・遊 |
| UI-A3 | 体力・スタミナ・ゲージ・回復数・残響・武器・ボスの体力が、戦いの邪魔をせず見える | 遊 |
| AR-01 | 主人公・敵 5・ボス 3・NPC 3・武器 4・盾・背景のすべてが自作で、仮の素材が残っていない | 数・絵 |
| AR-02 | 人型は顔を見せない。向き・大きさ・接地が正しい | 絵・遊 |
| AR-03 | 動きに予備動作・打撃・余韻の 3 段があり、武器の重さで間が違う。体や服が破れて見えない | 遊 |
| AR-04 | 色が藍・青緑・真鍮・塩の白。暖色は灯鐘・火・危険な攻撃だけ | 絵 |
| AR-05 | 外套・布・髪が揺れる | 遊 |
| AU-01 | 曲 8 が場面で切り替わり、つなぎ目で途切れない。沈王の 2 段階目で重なりが変わる | 遊 |
| AU-02 | 移動・攻撃・命中・盾・受け流し・灯鐘・UI・環境・敵の音が鳴り、大きすぎ・小さすぎがない | 遊 |
| AU-03 | 足音が石・水・砂で変わる。受け流しが鐘の音で鳴る | 遊 |
| AU-04 | ポーズ・終了・場面の切り替えで、止まるべき音が止まる。音量を種類ごとに変えられる | 遊 |

### 2.8 性能・納品（PF／RL）

| ID | 合格の条件 | 確かめ方 |
|---|---|---|
| PF-01 | 対象機（Radeon 760M・10 GB）の 1080p 出力・中画質で、60 fps を目標、30 fps を下回らない | 遊（画面の fps 表示。測定の検査は再開の指示まで行わない） |
| PF-02 | 内部解像度の縮小（FSR）と画質を設定で変えられる | 遊 |
| RL-01 | exe が単体で起動し、タイトルから遊べる（別のフォルダへ移しても動く） | 開・遊 |
| RL-02 | タイトルから結末 2 種の両方まで、コントローラーだけで通して遊べる | 遊 |
| RL-03 | 起動・終了・通しで落ちない。ログに `SCRIPT ERROR` がない | 開・遊 |
| RL-04 | Godot 4.8・GDScript・Jolt で作り、第三者の素材が入っていない | 数・読 |
| RL-05 | README・仕様書・テスト結果・遊び方がそろい、最新 | 読 |

基準の総数は **66**。

## 3. vision.md との対応表

### 4 章（規模）

| vision の項目 | ID |
|---|---|
| 想定プレイ時間 60〜90 分 | WD-06 |
| 区域 4 と近道でのつながり | WD-01、WD-03 |
| 灯鐘 5 と相互の移動 | WD-02 |
| 通常敵 5 種 | CB-04、CB-01 |
| ボス 3 体 | CB-05 |
| 武器 4・盾 1・軽強溜め走り回避後 | CB-06、OP-04 |
| 鐘技 2 | CB-07 |
| 能力 4 | GR-01 |
| アイテム 25 以上・隠し部屋 3・近道 3 以上 | WD-04、WD-03 |
| 含まないもの | 4.1 節（スコープ） |

### 5 章（操作感と入力）

| vision の項目 | ID |
|---|---|
| 背後の三人称視点・壁を避けるカメラ | CM-01、CM-02 |
| ロックオンと左右の切替 | CM-03 |
| 移動・走り | OP-01、OP-02 |
| 回避（無敵・方向） | OP-03 |
| ガード・受け流し → 致命・背後攻撃 | OP-05 |
| スタミナ | OP-06 |
| 体幹（よろけ） | CB-02 |
| 先行入力・打ち消しの規則 | OP-07 |
| 命中時の停止・火花・音・揺れ・振動 | CB-03 |
| 落下死 | CB-08、DT-03 |
| 敵は拠点で復活、ボスは復活しない | DT-01、WD-02 |
| 入力の割り当て表（12 行） | OP-01〜OP-05、OP-09、CM-03、IN-02 |
| すべての画面をコントローラーだけで | IN-01 |
| 機器ごとの表示の切替 | IN-03 |
| 割り当ての変更・遊び・感度・反転・振動 | IN-04、IN-05 |
| 切断で自動ポーズ | IN-06 |

### 9 章（完成の条件）

| vision の項目 | ID |
|---|---|
| 1. 結末 2 種までコントローラーだけで | RL-02、ST-02、IN-01 |
| 2. 死亡 → 復帰 → 回収、強化、保存と再開 | DT-01〜DT-03、GR-01、GR-02、SV-01〜SV-03 |
| 3. 仮の素材が残っていない | AR-01、AU-01、AU-02、AR-03 |
| 4. 説明書なしで覚えられる | ST-05、OP-08 |
| 5. exe が単体で起動 | RL-01、RL-03 |

### そのほかの章

| vision の項目 | ID |
|---|---|
| 2 章 柱 1「手応え」・死の納得 | CB-01、CB-03、CB-09 |
| 2 章 柱 2「音が中心」 | AU-01〜AU-03、CB-07 |
| 2 章 柱 3・4、既存作品を写さない | WD-03、WD-05、ST-03、ST-04 |
| 3 章 主人公・用語・NPC・結末 | AR-01、AR-02、ST-01〜ST-03、GR-01〜GR-03、UI-A3 |
| 6 章 美術（顔を見せない・色・3 段の動き・揺れ） | AR-01〜AR-05 |
| 7 章 曲 8・効果音 | AU-01〜AU-04 |
| 8 章 性能・FSR・エンジン・exe・セーブ | PF-01、PF-02、RL-01、RL-04、SV-03 |
| 初めて遊ぶ人の画面、納品の文書（vision にない補い） | UI-A1、UI-A2、RL-05 |

## 4. 計画

### 4.1 スコープ

- **含む**: vision.md 4 章の表のすべて、設定、セーブ、Windows の exe、文書。
- **含まない**: オンライン、キャラクター作成、クラフト、飛び道具の照準、大量の装備、音声の台詞、日本語以外の表示、ジャンプ、周回プレイ（2 周目）、防具の変更。
- 増やさない。足したくなったら 4.6 の変更管理を通す。

### 4.2 マイルストーン

| 段階 | 届く状態 | ディレクターに渡すもの | 状態 |
|---|---|---|---|
| M0 | 設計がそろい、主人公 1 体で制作の工程が成り立つ | 主人公の画像と動画（A0） | 済 |
| M1 | **1 部屋で、主人公が敵 1 体と本番のモデル・音で戦える** | プレイ 1: 手応え、カメラ、反応の速さ | 済（実装・審査・修正。PLAY-1 未） |
| M2 | タイトルからガルム撃破まで。死亡・回収・強化・保存ができる | プレイ 2: 導入の分かりやすさ、死に戻り、ガルム | 済（実装・確認・修正。PLAY-2 進行中） |
| M3 | 区域 B・C とイゼル。武器 4 種がそろう | プレイ 3: 探索と近道、敵の組み合わせ、イゼル | 済（実装・確認・修正。PLAY-3 未） |
| M4 | 大鐘楼・沈王・結末 2 種 | プレイ 4: 沈王の 2 段階、結末、全体の長さ | 済（実装・確認・修正。PLAY-4 未） |
| M5 | exe と文書の納品 | プレイ 5: 最初から最後まで | 進行中（exe 版 6fcac89・DOC-6 済、PLAY-5 未） |

- プレイの結果を待つ間も、次の段階の独立した行（制作・音・設計）は進める。
- M1 の手応えは、以後の敵とボスの全部に効く。M1 の感想で数値を直してから ENM-2 以降の技を作る。

### 4.3 見積り（3 点）

作業 1 行の時間は、dispatch 台帳の実装 56 件の実績（早い 5.4 分・通常 10.3 分・遅い 18 分）を使い、作業ボードの依存と「同時 2 本、同じ線は 1 本」の条件で並べて計算した。

| 届く所 | 早くて | 通常 | 遅くても |
|---|---|---|---|
| M1 のプレイ | 2 時間 | 4 時間 | 8 時間 |
| M2 のプレイ | 4 時間 | 8 時間 | 18 時間 |
| 納品の候補 | 6 時間 | 12 時間 | 28 時間 |

- 遅くても、には差し戻し・待ち・利用枠切れの分として 3 割を足した。ディレクターのプレイの時間は含まない。
- **この作品での実績はまだない。** 台帳の実績は別の作品の実装で、Blender の制作と音の合成は長くなりうる。A0 と CORE の実績が出たら計算し直す。

### 4.4 品質計画

- 区分と審査: A は段階ごとに 1 回、実装と別のモデルがコードを読む（量が多ければ PL がフォルダで分ける）。B は PL が差分と証拠を見る。C は設計書だけ 1 回（DOC-5）。再審査はしない。
- 差し戻しは「遊ぶ人に見える不具合・データの消失・仕様違反」だけ。軽いものは [test-report.md](test-report.md) の申し送りに書き、次に同じファイルを触る行で直す。
- 自動テスト（単体・変異・踏破・性能測定）は、ディレクターが再開を指示するまで書かない・回さない。各行の終わりに `--import` と起動でエラーが 0 件であることだけを確かめる。
- 制作物は、作った人が画像を自分で見て直した点を書く。動きは 8〜12 コマを並べて見る。静止画は動きの合格にしない。

### 4.5 リスク登録

| ID | リスク | 確率 | 影響 | 対応 | 検知 | 状態 |
|---|---|---|---|---|---|---|
| R-01 | 自作のモデル・動きが見られる品質に届かない | 中 | 大 | A0 で先に工程を作り切る。輪郭・霧・光で見せる | A0 の画像、プレイ 1 | 監視中 |
| R-02 | クリップ 175 個の量産が遅れる | 高 | 大 | 共通の動きは生成関数で共有。重い技から先に作る | 1 行の実績と見積りの差 | 監視中 |
| R-03 | ワーカーが止まる・方針を見失う | 中 | 中 | 1 依頼 1 目的・10 ファイル・1 時間。区切りごとにコミット | 1 時間通知がなければ生存を確認 | 監視中 |
| R-04 | 完了の待ちが失敗し、気づかない | 中 | 中 | ワーカーは自分でポーリング。PL は時刻を決めて確かめる | 作業ボードの状態と台帳の照合 | 監視中 |
| R-05 | 利用枠が尽きる | 中 | 中 | 割り振りの前に `quota.mjs`。別の枠へ引き継ぐ | 使用率 ÷ 経過割合 | 監視中 |
| R-06 | 報告と実際の結果が食い違う | 中 | 大 | 報告に終了コード・パス・コミット。PL が証拠を見る。「未確認」を書かせる | 差分・ログの確認 | 監視中 |
| R-07 | PC が突然落ちる・眠る | 中 | 大 | ワーカー同時 2 本、Godot と Blender は各 1 本。こまめなコミット。スリープを切る | イベントログ、時刻の飛び | 監視中 |
| R-08 | **Godot の書き出しテンプレートがこの PC にない**（`%APPDATA%\Godot\export_templates` が無いことを 2026-12-24 に確認） | 確定 | 大 | REL-1 の前に、4.8 stable .NET 版のテンプレートの導入をディレクターに承認してもらう | REL-1 | 解消（2026-12-25 にディレクターが承認。PL が公式の 4.8 stable .NET 版を、SHA-256・SHA-512 を確かめて導入。Windows x86_64 の分だけ） |
| R-09 | 内蔵 GPU で重い・メモリが足りない | 中 | 大 | [architecture.md](design/architecture.md) 11 章の予算。区域は 1 つずつ。FSR | プレイ中の fps 表示、OPT-1b | 軽減（OPT-1b で三角形 60 万以下。初回の境は監視中） |
| R-10 | 同じファイルの取り合いで壊れる | 低 | 中 | 持ち分のフォルダ、線ごとに 1 本、空の実装を先に作る | `git status`、起動のエラー | 監視中 |
| R-11 | 署名どおりでない部品がつながらない | 中 | 中 | CORE-2〜6 で全部の空の実装を先に作り、起動を確かめる | 起動のエラー、審査 | 解消（全 370 本読み込み・4 区域起動 ERROR 0） |
| R-12 | 難しすぎる・易しすぎる | 中 | 中 | 数値は `data/` だけで直せる。プレイごとに 1 回直す | ディレクターの感想 | 確定・受容（2026-12-25 D-047。想定のままでよい、POL-2 は行わない） |
| R-13 | テストなしで、後の変更が前の部品を壊す | 中 | 大 | 段階ごとに最初から通しで遊ぶ。検証用の 1 部屋を残す | プレイ 2〜5 | 受容（方針） |
| R-14 | 既存作品に似る | 低 | 大 | 名称・意匠・マップを写さない。審査の項目に入れる | DOC-5、REV | 監視中 |

### 4.6 変更管理

1. 指摘・仕様変更は、返事の前に下の表へ 1 行書き、スコープ・時間・利用枠への影響を見積もる。
2. vision.md に触れるものはディレクター、スコープ・優先順位は PM、それ以外は PL が決める。
3. 決まったら `docs/pm/decisions.md` に 1 行残し、設計書 → データ → コードの順で直す。

| 日付 | ID | 内容 | 影響 | 決定 |
|---|---|---|---|---|
| 2026-12-25 | D-042 | 遠景の大鐘楼・鎖の塔・街・岸に石の画像材質を適用 | KIT-6 の追加 | ディレクターの指摘で承認 |
| 2026-12-25 | D-045 | 配る版を 1.0.0 に固定し、自作アイコンと許諾文を同梱 | REL-1b の実施 | PL 決定 |
| 2026-12-25 | D-047 | 難しさは想定の値のまま維持し、POL-2（数値調整）を行わない | スコープ縮小、修正は重大不具合と感想のみ | ディレクター（難しさ）・PL（範囲） |
| 2026-12-25 | D-048 | 検証用の区域（`test_room`・`sample_*`）を残す | ふつうの遊びには出ないため削除不要 | PL 決定 |

### 4.7 報告

ワーカーの完了ごとに PL が作業ボードの状態を直す。段階の終わりにディレクターへ、できたこと・遊び方・確かめてほしい点（3 つ以内）・未確認・見積りとの差を伝える。

### 4.8 調達（担当とモデル）

担当は `agent-ops/config/model-routing.json` の種類ごとの鎖に従う。設計・審査は推論の強いモデル、コードと制作は実装の鎖、文書は軽いモデル。審査は実装と別のモデルにする。外部の素材は買わない・使わない。

## 5. 作業ボード

全 **139 行**（依存に循環はない。いちばん長い依存の列は 29 段）。1 行 = 1 依頼 = 1 目的・変更 10 ファイル以内（`.uid`・`.import` は数えない）・1 時間以内。越えそうなら始める前に PL が分ける。

- **区分**: A = 遊ぶ人に影響するコード、B = 道具・制作物、C = 文書、審 = 審査、遊 = ディレクターのプレイ。
- **線**: G = Godot を使う、B = Blender を使う、音 = Python で音を作る、文 = 文書と審査。**同時に動かすのは 2 本まで。違う線どうしで組む**（基本は G と、B か音か文）。同じ線どうしは、ロックや同じフォルダの取り合いになるので並べない。
- **並行できる行** = 依存が全部「済」で、線が違い、持ち分のフォルダが重ならない行。
- **状態**: 未・進行中・済・差し戻し・保留。直すのは PL だけ。

#### M0 設計と工程（7 行）

| ID | 目的 | 区分 | 持ち分 | 依存 | 線 | 状態 |
|---|---|---|---|---|---|---|
| P1 | 仕様書と全体設計（この文書） | C | docs/ | — | 文 | 済 |
| A0 | 主人公 1 体と動き 4 つで制作の工程を作り切る | B | tools/blender/、assets/characters/player/、tools/preview/ | — | B | 済 |
| DOC-1 | マップの設計 `world.md`（4 区域の平面と高さ、近道、灯鐘、敵 88 体以内・拾い物・隠し部屋の配置表、境の通路） | C | docs/design/world.md | P1 | 文 | 済 |
| DOC-2 | 物語の設計 `story.md`（会話・記録・碑文・道具の説明の全文、フラグごとの分岐、結末 2 種の流れ） | C | docs/design/story.md | DOC-1 | 文 | 済 |
| DOC-3 | 美術と画面の設計 `art.md`・`ui.md`（色、材質、光、区域ごとの部品表、各画面の配置） | C | docs/design/art.md、ui.md | DOC-1、A0 | 文 | 済 |
| DOC-4 | 音の設計 `audio.md`（4 音の動機、曲 8、効果音の全 ID、合成の方法と検査） | C | docs/design/audio.md | P1 | 文 | 済 |
| DOC-5 | 設計の審査（全体設計・戦闘・マップ。書いたモデルと別のモデル） | C | docs/design/（所見だけ） | DOC-1 | 文 | 済 |

#### M1 1 部屋で敵 1 体と戦える（29 行）

| ID | 目的 | 区分 | 持ち分 | 依存 | 線 | 状態 |
|---|---|---|---|---|---|---|
| CORE-1 | プロジェクトの骨組み（`project.godot` の物理・入力・描画、`.gitattributes`、`.gdignore`、起動シーン） | A | project.godot、src/main/ | P1 | G | 済 |
| CORE-2 | 共通の部品 1（`Defs` `HitData` `HitResult` `MoveData` `Hurtbox` `Health` `Poise` と、`AnimDriver` `ActorBase` の空の実装） | A | src/core/ | CORE-1 | G | 済 |
| CORE-3 | 共通の部品 2（`Hitbox` `Stamina` `StateMachine` `ActorState` `Interactable`、武器・盾・鐘技の型、`Player` の空の実装） | A | src/core/、src/player/player.gd | CORE-2 | G | 済 |
| CORE-4 | 型と空の実装 3（敵・ボス・区域・道具・成長の型、`EnemyBase` `EnemyDirector` `BossBase` `LevelRoot` `LevelLoader`） | A | src/core/data/、src/enemies/、src/bosses/、src/world/ | CORE-3 | G | 済 |
| CORE-5 | 空の実装 4（`CameraRig` `LockOnController` `UiRoot` `UiScreen`、`Events` `DataDB` `Settings` `InputDevice` `GameState`、登録） | A | src/camera/、src/ui/、src/autoload/ | CORE-4 | G | 済 |
| CORE-6 | 空の実装 5（`SaveManager` `AudioManager` `Fx` `Game`、登録、`main.gd` の接続） | A | src/autoload/、src/main/ | CORE-5 | G | 済 |
| CORE-7 | 数値の表と読み込み（`DataDB`、`moves/player` `moves/risen_folk`、武器・鐘技・成長・区域・敵の JSON、`data/README.md`） | A | data/、src/autoload/data_db.gd | CORE-6 | G | 済 |
| CORE-8 | `AnimDriver`・`ActorBase` の中身（再生・重ね・停止・骨への追従・命中の処理順） | A | src/core/ | CORE-7、A0 | G | 済 |
| CHR-1 | 主人公の移動・回避の残りのクリップ 11 | B | tools/blender/、assets/characters/player/ | A0、CORE-7 | B | 済 |
| WLD-1 | 検証用の 1 部屋（床・壁・段差・落下穴・敵の出現位置） | B | src/main/test_room.tscn | CORE-6 | G | 済 |
| PLY-1 | 移動・走り・ダッシュ・回避・落下（`PlayerInput` `PlayerMotor` と状態 5 つ） | A | src/player/ | CORE-8 | G | 済 |
| CAM-1 | カメラ（追従・壁よけ・感度・背後へ戻す・揺れ） | A | src/camera/camera_rig* | CORE-6 | G | 済 |
| CHR-2 | 主人公の直剣の残り 5 と防御 4 のクリップ | B | tools/blender/、assets/characters/player/ | CHR-1 | B | 済 |
| PLY-2 | 攻撃（連撃・強・溜め・走り・回避後、先行入力、打ち消し、スタミナ） | A | src/player/ | PLY-1 | G | 済 |
| CHR-3 | 主人公の被弾 4・致命 2・回復 1 のクリップ | B | tools/blender/、assets/characters/player/ | CHR-2 | B | 済 |
| CHR-4 | 潮起きの民のモデル | B | tools/blender/、assets/characters/risen_folk/ | A0 | B | 済 |
| CHR-5 | 通常敵で共用する動きの生成関数と、民のクリップ 13 | B | tools/blender/、assets/characters/risen_folk/ | CHR-4、CORE-7 | B | 済 |
| ENM-1 | 敵の基礎（感知・行動選択・同時に攻める数・復活）と民 | A | src/enemies/ | CORE-8、CHR-5 | G | 済 |
| PLY-3 | ガード・受け流し・被弾・死亡 | A | src/player/ | PLY-2、CHR-3 | G | 済 |
| CAM-2 | ロックオンと左右の切替 | A | src/camera/lock_on* | CAM-1、PLY-1 | G | 済 |
| PLY-4 | 体幹の崩れ・致命・背後攻撃（双方の位置合わせ） | A | src/player/、src/core/ | PLY-3、ENM-1 | G | 済 |
| UI-1 | HUD の戦闘部分（体力・スタミナ・ゲージ・回復数・ロックオンの印） | A | src/ui/hud/ | CORE-6、DOC-3 | G | 済 |
| AUD-1 | 音の再生の仕組み（バス・プール・曲の切替・無い ID の扱い） | A | src/autoload/audio_manager.gd、src/audio/ | CORE-6、DOC-4 | G | 済 |
| AUD-2 | 戦いの効果音と `kos/foley.py`、`sounds.json` の始まり（27 ID・55 本） | B | tools/audio/、assets/audio/sfx/、data/sounds.json | DOC-4 | 音 | 済 |
| AUD-2b | 足音・体・鐘技・民の音（25 ID・60 本） | B | 同上 | AUD-2 | 音 | 済 |
| FX-1 | 手応え（火花・飛沫・受け流しの輪・停止・揺れ・振動の接続） | A | src/fx/、src/autoload/fx.gd | PLY-2、CAM-1 | G | 済 |
| REV-1 | M1 の審査（コードを読む。1 回） | 審 | （所見だけ） | PLY-4、CAM-2、UI-1、AUD-1、FX-1 | 文 | 済 |
| FIX-1 | REV-1 の差し戻し 3 件と申し送り 6 件を直す | A | src/player/、src/ui/、src/enemies/、src/save/ | REV-1 | G | 済 |
| PLAY-1 | **ディレクターのプレイ 1**: 1 部屋の戦闘 | 遊 | — | REV-1、AUD-2、WLD-1 | 人 | 未 |

#### M2 区域 A を最初から最後まで（43 行）

| ID | 目的 | 区分 | 持ち分 | 依存 | 線 | 状態 |
|---|---|---|---|---|---|---|
| REL-1 | 書き出しの早い確認（テンプレートの導入は承認後。今のゲームを exe にして開く） | B | export_presets.cfg | CORE-6 | G | 済 |
| INP-1 | 触った機器の判別・ボタンの絵・切断で自動ポーズ・振動 | A | src/autoload/input_device.gd、assets/ui/glyphs/ | CORE-6 | G | 済 |
| INP-2 | 設定の保存と適用・割り当ての変更 | A | src/autoload/settings.gd | INP-1 | G | 済 |
| SAV-1 | 進行の正本 `GameState`（能力・残響・所持品・フラグ・響き溜まり） | A | src/autoload/game_state.gd | CORE-7 | G | 済 |
| SAV-2 | セーブ 3 枠（書く順・予備・壊れたファイル・版） | A | src/autoload/save_manager.gd、src/save/ | SAV-1 | G | 済 |
| SAV-3 | 道具と店の表（名前・説明を story.md から入れる） | A | data/items.json、data/shop.json | SAV-1、DOC-2 | G | 済 |
| WLD-2 | 区域の読み込みと境の通路 | A | src/world/level_loader*、region_gate* | CORE-6 | G | 済 |
| KIT-1a | 材質と、共通の建物の部品 17（石壁・床・階段・柱・扉・丸天井） | B | tools/blender/world/、assets/world/ | DOC-3 | B | 済 |
| KIT-1b | 共通の仕掛け・自然・遠景の部品 10（灯鐘・三つの鐘・霧の壁・昇降機・瓦礫・岩・遠景） | B | tools/blender/world/、assets/world/common/ | KIT-1a | B | 済 |
| WLD-3 | 灯鐘・打ち直す三つの鐘・落下死・響き溜まり | A | src/world/objects/（灯鐘・溜まり） | SAV-1、WLD-2、PLY-3、KIT-1b | G | 済 |
| WLD-4 | 拾い物・扉・近道・環境の領域 | A | src/world/objects/（拾い物・扉） | SAV-1、WLD-2、KIT-1b | G | 済 |
| GAM-1 | 進行の流れ（開始・続き・死亡・復帰・休息・移動・ポーズ） | A | src/autoload/game.gd | SAV-2、WLD-3 | G | 済 |
| CHR-6 | 主人公の道具と演出のクリップ 9 | B | tools/blender/、assets/characters/player/ | CHR-3 | B | 済 |
| PLY-5 | 回復・調べる・拾う・押す・休む・武器の切替 | A | src/player/ | PLY-4、SAV-1、CHR-6 | G | 済 |
| PLY-6 | 鐘技 2 種と共鳴ゲージ、広がる輪 `RingWave` | A | src/player/、src/fx/ | PLY-5 | G | 済 |
| UI-2 | 画面の土台とテーマ・タイトル・セーブ枠 | A | src/ui/ | DOC-3、INP-1、SAV-2 | G | 済 |
| UI-3 | 会話・碑文・確認・お知らせ・区域名（ボタンの絵の差し込み） | A | src/ui/message/ | UI-2、DOC-2 | G | 済 |
| UI-4 | 灯鐘のメニュー・レベルアップ・移動 | A | src/ui/rest/ | UI-2、GAM-1 | G | 済 |
| UI-5 | ポーズ・所持品・能力・記録 | A | src/ui/pause/ | UI-2、SAV-3 | G | 済 |
| UI-6 | 設定と割り当ての画面・切断の画面 | A | src/ui/settings/ | UI-2、INP-2 | G | 済 |
| CHR-7 | 潮起きの兵のモデル | B | tools/blender/、assets/characters/risen_soldier/ | CHR-5 | B | 済 |
| CHR-8 | 兵のクリップ 16 | B | tools/blender/、assets/characters/risen_soldier/ | CHR-7 | B | 済 |
| ENM-2 | 兵（盾・横への回り込み・崩し） | A | src/enemies/risen_soldier/、data/ | ENM-1、CHR-8 | G | 済 |
| CHR-9 | 渡し守ガルムのモデルと大櫂 | B | tools/blender/、assets/characters/garum/ | CHR-5 | B | 済 |
| CHR-10 | ガルムのクリップ 16 | B | tools/blender/、assets/characters/garum/ | CHR-9 | B | 済 |
| BOS-1 | ボスの基礎・闘技場・霧・体力の棒 | A | src/bosses/、src/ui/hud/boss_bar* | ENM-1、GAM-1、UI-1 | G | 済 |
| BOS-2 | ガルムの技 7 つ | A | src/bosses/garum/、data/ | BOS-1、CHR-10 | G | 済 |
| CHR-11 | NPC 3 人のモデル | B | tools/blender/、assets/characters/（eda・tolk・pilgrim） | CHR-5 | B | 済 |
| CHR-12 | NPC のクリップ 6 | B | 同上 | CHR-11 | B | 済 |
| NPC-1 | 会話の仕組みとエダ（レベルアップ） | A | src/npc/、data/text/dialogue.json | UI-3、UI-4、CHR-12 | G | 済 |
| KIT-2 | 区域 A の背景部品（船着き場・墓標・舟・岸の小屋） | B | tools/blender/world/、assets/world/a_shore/ | KIT-1b | B | 済 |
| WLD-5 | 区域 A の地形・衝突・ナビ | A | src/world/levels/a_shore/ | WLD-2、KIT-2 | G | 済 |
| WLD-6 | 区域 A の配置（敵・拾い物・碑文の導入・エダ・ボス） | A | src/world/levels/a_shore/ | WLD-5、WLD-3、WLD-4、NPC-1、ENM-2、BOS-2 | G | 済 |
| WLD-7 | 区域 A の光・霧・水 | B | src/world/levels/a_shore/、src/fx/water* | WLD-6 | G | 済 |
| AUD-3 | 曲「タイトル」「岸」（3 本）、`music.json` の始まり | B | tools/audio/、assets/audio/music/ | AUD-2 | 音 | 済 |
| AUD-4 | 曲「ボス汎用」（3 層）、環境音「岸」、遠い鐘 | B | tools/audio/、assets/audio/ | AUD-3 | 音 | 済 |
| AUD-4b | 画面・灯鐘・三つの鐘・扉の音（41 ID・55 本） | B | tools/audio/、assets/audio/sfx/ | AUD-2 | 音 | 済 |
| AUD-4c | 兵とガルムの音（14 ID・32 本。M3 から前倒し） | B | 同上 | AUD-2 | 音 | 済 |
| REV-2 | M2 の審査 | 審 | （所見だけ） | WLD-7、PLY-6、UI-5、UI-6 | 文 | 済 |
| GATE-1a | 区切り 1（区域 A）の確認だけ 前半: 操作・機器・カメラ・戦闘・画面の 29 基準 | 審 | docs/test-report.md（結果だけ） | UI-5、UI-6 | G | 済 |
| GATE-1b | 同 後半: 死亡・成長・保存・世界・美術・音・重さ | 審 | 同上 | GATE-1a | G | 済 |
| FIX-2a | 区切り 1 のまとめ直し: 主人公・敵・画面 | A | src/player/、src/enemies/、src/bosses/、src/fx/、src/ui/ | GATE-1a、GATE-1b、REV-2 | G | 済 |
| FIX-2b | 同: 世界とカメラ | A | src/world/、src/camera/、src/save/safe_ground.gd | 同上 | G | 済 |
| FIX-2c | 試遊前の確認で見つけたカメラの 2 件（小舟の際の跳び、撃破の直後に岩の中を通る）と重さ | A | src/camera/、data/camera.json | FIX-2b | G | 済 |
| FIX-2d | 岸の試遊の感想: 転がりの終わりの勢い、キャンセルの音 | A | src/player/、data/player.json、tools/audio/、assets/audio/sfx/ | FIX-2c | G・音 | 済 |
| PLAY-2 | **ディレクターのプレイ 2**: タイトルからガルム撃破まで | 遊 | — | REV-2、AUD-4、AUD-4b、AUD-4c | 人 | 進行中 |

#### M3 区域 B と C（33 行）

| ID | 目的 | 区分 | 持ち分 | 依存 | 線 | 状態 |
|---|---|---|---|---|---|---|
| CHR-13 | 大鉈のモデルと動き 5 | B | tools/blender/、assets/characters/weapons/、player/ | CHR-6 | B | 済 |
| CHR-14 | 長槍・王の剣のモデルと動き 6 | B | 同上 | CHR-13 | B | 済 |
| PLY-7 | 武器 3 種の技と切り替え（大鉈の踏ん張り・王の剣の波） | A | src/player/、data/ | PLY-6、CHR-14 | G | 済 |
| CHR-15 | 灯持ちのモデル | B | tools/blender/、assets/characters/lantern_bearer/ | CHR-5 | B | 済 |
| CHR-15b | 灯持ちのクリップ 13（rise を含む） | B | 同上 | CHR-15 | B | 済 |
| CHR-16 | 塩の槍兵のモデル | B | tools/blender/、assets/characters/salt_lancer/ | CHR-5 | B | 済 |
| CHR-17 | 槍兵のクリップ 16（`rise` を含む） | B | 同上 | CHR-16 | B | 済 |
| CHR-18 | 鐘割りのモデル | B | tools/blender/、assets/characters/bell_breaker/ | CHR-5 | B | 済 |
| CHR-18b | 鐘割りのクリップ 11 | B | 同上 | CHR-18 | B | 済 |
| ENM-3 | 灯持ち（火の玉・火だまり） | A | src/enemies/lantern_bearer/、projectile* | ENM-1、CHR-15b | G | 済 |
| ENM-4 | 塩の槍兵 | A | src/enemies/salt_lancer/ | ENM-1、CHR-17 | G | 済 |
| ENM-5 | 鐘割り | A | src/enemies/bell_breaker/ | ENM-1、PLY-6、CHR-18b | G | 済 |
| FX-2 | 火・塩・鐘の波・残響の回収・水面の効果 | A | src/fx/ | FX-1 | G | 済 |
| UI-7 | 店と鍛冶の画面 | A | src/ui/shop/ | UI-2、SAV-3 | G | 済 |
| NPC-2 | トルクと巡礼（場所の移り変わり・分岐）。岸のトルクの小屋の移動（D-026）と、話す間に主人公の剣先が人を向かない直し | A | src/npc/、data/text/dialogue.json | NPC-1、UI-7 | G | 済 |
| KIT-3 | 区域 B の背景部品（家・屋根・水路・橋・昇降機） | B | tools/blender/world/、assets/world/b_town/ | KIT-2 | B | 済 |
| WLD-8 | 区域 B の地形・衝突・ナビ・近道 | A | src/world/levels/b_town/ | WLD-5、KIT-3 | G | 済 |
| WLD-9 | 区域 B の配置・鐘・NPC | A | src/world/levels/b_town/ | WLD-8、WLD-6、ENM-3、ENM-5、NPC-2、PLY-7 | G | 済 |
| WLD-10 | 区域 B の光・霧・水 | B | src/world/levels/b_town/ | WLD-9 | G | 済 |
| AUD-5 | 曲「沈み街」「塩の墓所」（4 本） | B | tools/audio/、assets/audio/music/ | AUD-3 | 音 | 済 |
| AUD-5b | 環境音「沈み街」「墓所」「鐘楼」「通路」と B の物の音 | B | tools/audio/、assets/audio/ | AUD-4 | 音 | 済 |
| AUD-6 | 槍兵・灯持ち・鐘割り・王の剣の波の音（26 ID・52 本） | B | tools/audio/、assets/audio/sfx/ | AUD-2 | 音 | 済 |
| AUD-6b | イゼルと沈王の音（18 ID・34 本） | B | 同上 | AUD-6 | 音 | 済 |
| CHR-19 | 塩の聖女イゼルのモデル | B | tools/blender/、assets/characters/izel/ | CHR-10 | B | 済 |
| CHR-20 | イゼルのクリップ 16 | B | 同上 | CHR-19 | B | 済 |
| BOS-3a | イゼル 前半: 体・刃の技 4・登場と撃破 | A | src/bosses/izel/、data/ | BOS-2、PLY-6、CHR-20 | G | 済 |
| BOS-3b | イゼル 後半: 塩柱・輪・塩片の効果と、壊れる柱 | A | 同上、src/fx/ | BOS-3a、KIT-4 | G | 済 |
| KIT-4 | 区域 C の背景部品（塩の柱・棺・聖堂） | B | tools/blender/world/、assets/world/c_crypt/ | KIT-3 | B | 済 |
| WLD-11 | 区域 C の地形・衝突・ナビ・近道 | A | src/world/levels/c_crypt/ | WLD-8、KIT-4 | G | 済 |
| WLD-12 | 区域 C の配置・隠し部屋・ボス | A | src/world/levels/c_crypt/ | WLD-11、WLD-9、ENM-4、BOS-3b | G | 済 |
| WLD-13 | 区域 C の光（暗所と灯持ちの明かり） | B | src/world/levels/c_crypt/ | WLD-12 | G | 済 |
| REV-3 | M3 の審査 | 審 | （所見だけ） | WLD-10、WLD-13 | 文 | 済 |
| GATE-2a | 区切り 2 の確認だけ 前半: 街・武器・店・転がり | 審 | docs/test-report.md | WLD-10、FX-2 | G | 済 |
| GATE-2b | 同 後半: 墓所・イゼル・ガルムの再確認 | 審 | docs/test-report.md | WLD-13 | G | 済 |
| FIX-3a | 区切り 2 のまとめ直し 前半: 街・三つの鐘・転がり | A | src/world/levels/b_town/、src/world/objects/toll_bell.gd、src/player/、src/enemies/ | GATE-2a、REV-3 | G | 済 |
| FIX-3b | 同 後半: 墓所・イゼル・ガルム | A | src/world/levels/c_crypt/、src/bosses/、data/ | GATE-2b、REV-3 | G | 済 |
| PLAY-3 | **ディレクターのプレイ 3**: 区域 B・C とイゼル | 遊 | — | REV-3、AUD-6b、AUD-5b | 人 | 未 |

#### M4 区域 D と結末（14 行）

| ID | 目的 | 区分 | 持ち分 | 依存 | 線 | 状態 |
|---|---|---|---|---|---|---|
| CHR-21 | 沈王オルドレンのモデル | B | tools/blender/、assets/characters/oldren/ | CHR-20 | B | 済 |
| CHR-22 | オルドレンの共通の動き 9 と 1 段階目の技 5 | B | 同上 | CHR-21 | B | 済 |
| CHR-23 | オルドレンの 2 段階目の技 4 と段階の切り替え 1 | B | 同上 | CHR-22 | B | 済 |
| CHR-24 | 主人公の回避 5 つのクリップを、FIX-2d の新しい進み方で焼き直す（起き上がりの足のすべり）。鐘割りと民の明るい所だけを明るくする（D-040）。出入口 `arch_4` の真鍮の帯を、汚れた筋に見えないよう控えめにする | B | tools/blender/、assets/characters/ | CHR-23、FIX-2d | B | 済 |
| BOS-4 | オルドレンの 1 段階目 | A | src/bosses/oldren/、data/ | BOS-3b、CHR-22 | G | 済 |
| BOS-5 | オルドレンの 2 段階目（鐘の衝撃波・拍に合わせる） | A | src/bosses/oldren/、data/ | BOS-4、CHR-23 | G | 済 |
| KIT-5 | 区域 D の背景部品（大鐘・歯車・玉座・階段） | B | tools/blender/world/、assets/world/d_tower/ | KIT-4 | B | 済 |
| WLD-14 | 区域 D の地形・衝突・ナビ・近道 | A | src/world/levels/d_tower/ | WLD-11、KIT-5 | G | 済 |
| WLD-15a | 区域 D の配置: 敵・拾い物・巡礼・音 | A | src/world/levels/d_tower/ | WLD-14、WLD-12 | G | 済 |
| WLD-15b | 区域 D の沈王の戦いの場（霧・大鐘・印） | A | src/world/levels/d_tower/ | WLD-15a、BOS-5 | G | 済 |
| WLD-16 | 区域 D の光・霧 | B | src/world/levels/d_tower/ | WLD-15a | G | 済 |
| AUD-7 | 曲「大鐘楼」「沈王」（2 段階の重なり） | B | tools/audio/、assets/audio/music/ | AUD-6 | 音 | 済 |
| AUD-8 | 曲「結末」と大鐘の完全な 4 音 | B | tools/audio/、assets/audio/ | AUD-7 | 音 | 済 |
| END-1a | 結末を流す仕組みと「弔鐘」・制作の表示 | A | src/ui/ending/、src/world/ending/ | UI-3、AUD-8、WLD-14 | G | 済 |
| END-1b | 結末「沈黙」と、結末を選ぶ物 | A | src/ui/ending/、src/world/objects/final_choice* | END-1a、WLD-15b | G | 済 |
| REV-4 | M4 の審査 | 審 | （所見だけ） | END-1b、WLD-16 | 文 | 済 |
| GATE-3a | 区切り 3 の確認だけ 前半: 大鐘楼・沈王・墓所の難しさ・引っかかり | 審 | docs/test-report.md | WLD-15b、WLD-16、OPT-1a | G | 済 |
| GATE-3b | 同 後半: 結末 2 種・始めから終わりまでの通し・保存 | 審 | docs/test-report.md | END-1b | G | 済 |
| FIX-4a | 墓所の鐘室で倒れると復帰でゲームごと落ちる（BUG-009）のを先に直す | A | src/world/level_load*.gd と原因の場所 | GATE-3a | G | 済 |
| FIX-4b | 大鐘楼の詰所・控えの間と、墓所の棺の谷の敵の配置をやさしくする（GATE-3a の所見） | A | src/world/levels/d_tower・c_crypt の .tscn、docs/design/world.md 9 章 | GATE-3a | G | 済 |
| FIX-4c | 小さな不具合 6 件: 幅 8 m の霧、巡礼の小鐘、鐘割りの被弾の音、時計の針、初回の暗転の表示、制作の表示 | A | 依頼書のとおり | REV-4、POL-1a、REL-1 | G | 済 |
| FIX-4 | 残り: 結末の後の復帰先（REV-4 の 2）と申し送り 4 件、GATE-3b の所見 | A | 所見の場所 | GATE-3a、GATE-3b、REV-4 | G | 済 |
| PLAY-4 | **ディレクターのプレイ 4**: 大鐘楼から結末 2 種 | 遊 | — | REV-4 | 人 | 未 |

#### M5 仕上げと納品（7 行）

| ID | 目的 | 区分 | 持ち分 | 依存 | 線 | 状態 |
|---|---|---|---|---|---|---|
| KIT-6 | 遠景の塔・街・岸に石の表情を付ける（ディレクターの指摘 2026-12-25） | B | tools/blender/world/、assets/world/common/、assets/world/shared/ | WLD-16 | B | 済 |
| OPT-1a | 灯した灯鐘の重さ・岸の組み直し・区域の境の引っかかり | A | src/world/、src/world/levels/a_shore/、src/fx/ | WLD-16、GATE-2b | G | 済 |
| OPT-1b | 画質 3 段階と、11 章の予算（三角形・描画回数・光・画像）の点検と削減 | A | src/world/levels/、assets/ | OPT-1a、PLAY-4 | G | 済 |
| POL-1a | 仮の素材・`STUB`・未使用の ID・文言の抜けの片付け | A | （見つけた部品） | KIT-6 | G | 済 |
| POL-1b | 残りの磨き: ガルム撃破のカメラの跳び、倒れた時の武器の沈み、足りない環境音（寝所の海・外壁の風） | A | （見つけた部品） | FIX-4 | G | 済 |
| POL-1c | 主人公が倒れた時の武器の沈みと、カメラの変更（POL-1b）がふだんの移動を悪くしていないかの確認 | A | assets/characters/player/、src/camera/camera_glide.gd | POL-1b | G | 済 |
| POL-2a | 感想を待たずに直せる納品前の小さな残り 6 件と、遊び方の同梱 | A | src/autoload/、src/ui/、src/camera/、src/world/objects/、tools/release/ | OPT-1b、POL-1c | G | 済 |
| POL-2 | プレイ 1〜4 の感想で残した調整（数値だけ。1 回分）→ 行わない（D-047。難しさは想定のまま） | A | data/、docs/design/combat.md | OPT-1b、POL-1b | G | 済 |
| REL-1b | exe のアイコン（自作）・版の番号・Godot の許諾の文 | A | assets/ui/icon/、export_presets.cfg、project.godot の icon、tools/release/ | REL-1 | B | 済 |
| REL-2a | 納品候補の exe の書き出しと、単体での確認（感想を待つ間に先に行う） | A | build/ | POL-2a、REL-1 | G | 済 |
| FIX-5 | BUG-010（初回の暗転の明けに炎が写る）と、REV-5 の所見 | A | 所見の場所 | REL-2a、REV-5 | G | 済 |
| REL-2 | exe の書き出しと、単体での起動の確認 | A | export_presets.cfg、build/ | POL-2、REL-1 | G | 済 |
| CLR-1 | 最強の操作役で、墓所の後半と大鐘楼が想定の値のまま 1 回突破できるかを確かめる（D-049。確認だけ） | 審 | docs/screenshots/clr1/ | FIX-5 | G | 済 |
| REV-5 | 納品前の統合の審査 | 審 | （所見だけ） | POL-2a | 文 | 済 |
| DOC-6a | 遊び方と README の下書き | C | docs/play-guide.md、README.md | REL-1 | 文 | 済 |
| DOC-6 | README・spec・test-report・遊び方を最新にする | C | README.md、docs/ | REV-5 | 文 | 済 |
| PLAY-5 | **ディレクターの最終の通し**: exe で最初から最後まで | 遊 | — | DOC-6 | 人 | 済 |

#### M6 プレイの感想での直し（1.0.1）

| ID | 作業 | 区分 | 持ち分 | 前の作業 | 使う道具 | 状態 |
|---|---|---|---|---|---|---|
| CHR-25 | 大鉈の攻撃 5 つの動きを直す | A | tools/blender/player_cleaver.py、assets/characters/player/ | PLAY-5 | B・G | 済 |
| CHR-26 | 鐘割りの、輪を出す 2 技の動きを直す | A | tools/blender/bell_breaker_*、assets/characters/bell_breaker/ | PLAY-5 | B・G | 済 |
| CHR-27 | 主人公の武器の握りと、手首の折れ・裏返りを直す（鐘割りの右手は CHR-26b に足す） | A | tools/blender/player_*、assets/characters/player/、data/weapons.json の grip | CHR-25 | B・G | 済 |
| ENM-6 | 雑魚の連打対策と、致命の整理（D-050・D-051） | A | src/enemies/、src/player/、data/ | PLAY-5 | G | 済 |
| REV-6 | ENM-6 の審査（1 回） | 審 | （所見だけ） | ENM-6 | 文 | 済 |
| CLR-2 | 最強の操作役で 2 区間をもう 1 度突破（D-049。敵の規則が変わるため） | 審 | docs/screenshots/clr2/ | ENM-6、CHR-26 | G | 済 |
| ENM-6d | 「1 対 1 の時だけ打ち返す」案（既定は切り）と、その測定。**D-052 で不採用**（ENM-7 で外す） | A | src/enemies/、data/enemies.json | CLR-2 | G | 済 |
| CHR-28 | 民・槍兵・灯持ちの跳びのき（`evade_b`、0.60 秒）を作る（D-052） | A | tools/blender/、assets/characters/、data/moves/ の 3 種 | D-052 | B・G | 済 |
| ENM-7 | 雑魚の連打対策を行動で作り直す。続けて 2 回ひるむと、種類ごとの動きで抜けて返す（D-052） | A | src/enemies/、data/enemies.json | D-052 | G | 済 |
| REV-7 | ENM-7 の審査（1 回。コードを読むだけ） | 審 | （所見だけ） | ENM-7 | 文 | 進行中 |
| CLR-3 | 最強の操作役で 2 区間を各 1 度突破（D-049。敵の規則が変わるため） | 審 | docs/screenshots/clr3/ | ENM-7、CHR-28 | G | 進行中 |
| REL-3 | 1.0.1 の書き出しと zip | A | export_presets.cfg、build/ | REV-7、CLR-3 | G | 未 |

## 6. 設計書の目次

| 文書 | 内容 | 読む人 |
|---|---|---|
| [design/vision.md](design/vision.md) | 方針の正本 | 全員 |
| [design/architecture.md](design/architecture.md) | フォルダ、部品どうしの約束、レイヤー、入力、データ、セーブ、読み込み、骨とクリップ | 全員（自分の部品の節） |
| [design/save.md](design/save.md) | 進行とセーブを呼ぶ側の約束、書く順、壊れた記録、抜け道の点検 | SAV・GAM・WLD・UI・BOS |
| [design/combat.md](design/combat.md) | 戦闘の規則と数値、敵とボスの技、収支 | PLY・ENM・BOS・CAM・CHR・CORE-7 |
| [design/characters.md](design/characters.md)・[design/animation.md](design/animation.md) | キャラクター制作の工程（形・骨格・敵を足す手順）・動きの作り方。体ごとの記録は [characters-notes.md](design/characters-notes.md)・[animation-notes.md](design/animation-notes.md) | CHR |
| [design/world.md](design/world.md)（DOC-1） | マップと配置 | WLD・KIT |
| [design/story.md](design/story.md)（DOC-2） | 会話・文言・結末 | NPC・UI・END |
| [design/art.md](design/art.md)・[design/ui.md](design/ui.md)（DOC-3） | 美術・画面。部品と光の実測は [art-notes.md](design/art-notes.md) | KIT・UI・FX |
| [design/audio.md](design/audio.md)（DOC-4） | 曲と効果音 | AUD |
| [test-report.md](test-report.md) | テスト観点と最新の結果 | 全員 |
| [test-history/](test-history/) | 過去の区切りの記録・基準の詳細履歴・直し終えた欠陥と申し送り | 全員（経緯確認時） |
| [pm/README.md](pm/README.md)、[pm/decisions.md](pm/decisions.md) | 体制と決定ログ | PL・PM |
