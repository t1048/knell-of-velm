# 画面を 1 つ足す手順

配置と色は [docs/design/ui.md](../../docs/design/ui.md)、文は [docs/design/story.md](../../docs/design/story.md) 8 章（`data/text/ui.json` に全部写してある）。手本は `slots/slots_screen.gd`（一覧と確認）と `message/message_screen.gd`（重ねる板）、`message/note_screen.gd`（長い文）。

## 手順

1. **ファイルを決まった場所に置く。** 場所は `ui_root.gd` の `SCREENS` に全画面ぶん書いてある（例: `rest` は `src/ui/rest/rest_screen.gd`）。置けば開くようになるので、`ui_root.gd` は直さない。`.tscn` にしたいときだけ、表のパスを替える。
2. **`UiScreen` を継ぐ。** `open(params)` の先頭で `super(params)` を呼び、部品を `put(部品, Rect2(...))` で置く。数は ui.md 6 章の表をそのまま使う（1920×1080 が中央に来る）。
3. **`_init` で性質を決める**（先頭で `super()`）。

   | 変数 | 始め | 意味 |
   |---|---|---|
   | `pauses_game` | true | 遊びの時間を止める。灯鐘・会話・店は false |
   | `covers` | true | 下の画面の中身を隠す。板を重ねるだけなら false |
   | `open_sound`・`close_sound` | `ui_open`・`ui_close` | 鳴らさないなら `&""` |

4. **取り込み → 全 .gd の読み込み → 起動**（AGENTS.md 3 章）を通す。

```gdscript
class_name RestScreen
extends UiScreen

func _init() -> void:
	super()
	pauses_game = false

func open(params: Dictionary) -> void:
	super(params)
	put(UiRope.new(), Rect2(118, 560, 24, 216))
	var leave := UiItem.new(DataDB.get_text(&"rest_leave"))
	leave.accepted.connect(ui.close_top)
	put(leave, Rect2(160, 704, 560, UiItem.ROW))
	var bar := put(HintBar.new(), Rect2(160, 964, 1600, 56)) as HintBar
	bar.set_hints([[&"ui_accept", &"hint_accept"], [&"ui_cancel", &"hint_leave"]])
```

## 部品

| 部品 | 使い方 |
|---|---|
| `UiItem` | 選べる物 1 つ。`text`、右の値 `value_text`、使えない理由 `reason`、決定 `accepted`。`centered` でボタンの形。別の見た目は、継いで `_draw_face` を上書きする（`SlotCard`） |
| `UiRope` | 縦の綱。置くだけで、選んだ項目の横へ鐘が滑る |
| `UiTabs` | 横の札。`UiTabs.new(名前の並び)`、`set_current(番号)`。画面の `on_tab` で替え、`click` の始めに `get_tab_at(at)` を聞く（手本 `settings/settings_screen.gd`） |
| `HintBar` | 操作の帯。`set_hints([[アクション, 文言のキー], …])`。絵は機器に合わせて替わる。組 `ui_side`（左右）・`ui_tab`（札）も使える |
| `add_backing()`・`add_heading(文)` | 暗い板と見出し |
| `Label` | `theme_type_variation` に `UiHeading`・`UiItemText`・`UiNumber`・`UiNote`。書かなければ本文 30 |
| `UiShapes`・`UiStyle` | `_draw` の中で使う鐘・光・塩の線・文字と色 |
| `GlyphLabel` | 文の中の `{dodge}` を、今の機器のボタンの絵にする。`GlyphLabel.new(文字の大きさ, 行の間隔, 中央ぞろえか)` と `set_glyph_text(文)` |
| `ScrollText` | 枠より長くてもよい文。画面の `on_scroll(行)` と `on_move` を `scroll(行)` へ渡す。`get_overflow()` が 0 より大きい間だけ、帯に `ui_scroll` を出す |
| `await ui.ask(&"confirm_title")` | 確認の板。進むなら true。文は `confirm_title`・`_yes`・`_no` |

## ポーズの札

`pause/pause_screen.gd` が一覧・選択・操作の帯を持ち、札 1 枚は `PausePage` を継ぐ。上書きするのは、並べる物 `get_ids`、行の名前と値 `fill`、右の中身 `show_item`、決定の文言 `get_action`（空なら何も起きない行）と動き `use`。進行を変えたら `changed` を出すと、一覧が読み直される。

## 店と打ち直し

`shop/` の 2 つの画面は、右の中身 `TradeDetail` を共に使う。`show_item`（絵・名前・説明）と `show_lines`（「前 → 後」の行 `TradeDetail.Line` と、できない理由 `make_warn`）に、`GameState` から読んだ値を渡す。できなければ `deny()`、済んだら `flash()`。

- 開く側は `Game.set_scripted(true)` → `await ui.open_screen(&"shop").closed`（閉じ始めた時。消える動きは待たない） → `set_scripted(false)`（手本 `Npc._talk`）。params は要らない。
- 進行は決めた瞬間に 1 度で変え、音や光の間に分けない。攻撃を受けて途中で閉じても、払っただけにならない。
- 確かめるときは `'--' --level=test_room`。開始点の左後ろに、鐘片と残響をくれる桶、店（樽）、打ち直し（炉）がある。

## 画面を開かずに文を出す

遊びを止めない物は、画面にせず `Game.get_ui()` の次を呼ぶ。

| 呼ぶ物 | 使う所 |
|---|---|
| `show_reading(文, 読んだ物)` | 碑文、開かない物。操作は止まらないので、`Game.set_scripted` は要らない |
| `show_toast(文, 絵)` | 左の小さな知らせ。**拾った物の名前は `Events.item_gained` から自動で出る**ので呼ばない |
| `show_banner(種類, 文)` | 中央の大きな知らせ。`&"bell"`・`&"boss_down"`。区域名は `Events.region_entered` から自動 |

会話は画面 `dialogue`。呼ぶ側が `Game.set_scripted(true)` で操作を止め、`await …finished` の後に戻す。開き方と結果の値は `message/dialogue_screen.gd` の先頭。

## 操作

入力を読むのは `UiRoot` だけ。画面は次を上書きする: `on_move(step, held)`（上下左右。始めは近い項目へ移る。値を変える行では、左右だけ自分で扱い、残りは `super` へ）、`on_tab(step)`、`on_detail()`、`on_scroll(行)`（右スティックとホイール）、`on_cancel()`（true で閉じる）、`on_revealed()`（上の画面が閉じた。値を読み直す）、`get_first_focus()`（始めの選択）。

- 選択は、`UiItem` が 1 つでも見えていれば必ずどこかにある。項目を消しても、同じ番号の次の項目へ移る。Godot のフォーカス（`grab_focus`）は使わない。
- 押し続けの速さ（0.40 秒、以後 0.10 秒）は `UiNavigator`。`held` は押し続けている秒。
- `await` の後は、画面が閉じているかもしれない。続けて触る前に `is_inside_tree()` を確かめる。

## 落とし穴

- `_process` を上書きしたら `super(delta)` を呼ぶ。忘れると、開く動きが始まらず透明のままになる。
- `_init` を上書きしたら `super()` を呼ぶ。忘れると `page` が木に入らない。
- `HintBar.set_hints` に変数を渡すときの型は `Array[Array]`。
- `ScrollText` を部品の中に置くときは、`_ready` で足して大きさを決める。`_init` で決めると幅が 0 のままになり、文が出ない（ERROR も出ない）。
- 旅を始める・続ける・タイトルへ戻るのは `Game.new_game`・`continue_game`・`return_to_title`。画面は暗くなってから `Game` が閉じる。呼んだ瞬間から操作を受けないので、連打で二重に始まらない。`continue_game` が読めなかったときは、`SaveManager.get_active_slot()` がその枠にならない。
