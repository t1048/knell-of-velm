# 話せる人を 1 人足す手順

約束（署名）は [architecture.md](../../docs/design/architecture.md) 5.10、文と選び方の正本は [story.md](../../docs/design/story.md) 4 章。手本は、岸のエダ（`a_shore.tscn` の `Interactables/Eda`）。

| ファイル | 役割 |
|---|---|
| `npc.tscn`・`npc.gd` | 人 1 人。話す流れ、近づいた人への気づき、斬られた時、体の当たり |
| `dialogue_picker.gd` | 印から会話を選ぶ（story.md 4.1） |
| `npc_gaze.gd` | 首と頭だけを、相手のほうへ向ける |
| `talk_view.gd` | 話す間のカメラの位置 |
| `hearth.tscn` | 小屋の前の焚き火。`kit` に区域の材質を入れる |

## 会話を足す（`data/text/dialogue.json`）

1 つの会話が 1 行。キーは [data/README.md](../../data/README.md) の「会話」。**並びに意味がある**: 同じ人・同じ場所の `stage` は、後ろにある物ほど進んだ段階、`aside` は上から順に出る。文を変えるときは、先に story.md を直す。

## 人を足す

1. `assets/characters/<ID>/<ID>.glb` と `data/moves/<ID>.json`（いつもの仕事と、話す動き。どちらもループ）を用意する。首の骨は `Neck`・`Head`。
2. `data/text/ui.json` に名前（`npc_<ID>`）、`data/npcs.json` に行を足す。

   | キー | 意味 |
   |---|---|
   | `name` | 会話の板に出す名前のキー |
   | `loop`・`talk` | いつもの動きと、話す間の動き |
   | `opens` | 最後まで聞いた後に開く画面（エダは `level_up`） |
   | `menu` | 最後の文の後に選ぶ物。画面の ID → 文言のキー。最後は `leave`（トルクの 3 択）。`opens` とは一緒に使わない |
   | `body`・`eye` | 当たりの筒の [半径, 高さ] と、顔の高さ m |
   | `head_turn`・`notice`・`startle` | 省略できる。首の角度 50 度、気づく距離 4.5 m、斬られて手を止める 1.2 秒 |

3. 区域の `Interactables` に `npc.tscn` を置き、`npc_id`・`place`・`hidden_parts` を書く。**+Z がその人の正面。** 正面 2.5 m と、その左右を平らに空ける（主人公が 1.7 m の間を取って向き合い、カメラが斜め後ろ 3.1 m に入る）。

   | 人 | `place` | `hidden_parts` |
   |---|---|---|
   | トルク | 店 `b_b`、拠点 `a_e` | 工房に金床があれば `Anvil` |
   | 巡礼 | `a_j` → `b_o` → `c_f` → `d_h` | なし → `Pot` → `Pot`・`Blanket` → `Pot`・`Blanket`・`Sail` |

4. 取り込み → 全 .gd → 起動（AGENTS.md 3 章）。起動のログの「DataDB: 誤り 0 件」で、印の形・人の ID・繰り返しの抜けが分かる。

**いる・いないの切り替え（印で現れる・去る）は、まだ無い。** NPC-2 が作る。

## 決まり

- 話し終えると印が立つ。戻るボタンで飛ばしても立ち、その時は後の画面を開かない。**攻撃を受けて途切れた会話は、印を立てない**（次に、初めから聞ける）。
- 話している間も、主人公は無敵ではない。攻撃を受けると、会話も、後の画面も閉じて、操作が戻る。
- 人は傷つかず、話さなくなることもない。斬ると刃は素通りし、手を止めて顔を上げる。文は出さない。
- `AnimDriver` の時計を止めて手を止めるときは `set_frozen` でなく `play_loop(動き, 0.0)`。`set_frozen` では姿勢が書き直されず、`NpcGaze` の足した角度が毎刻み積もる。
