class_name SaveMigrations
extends RefCounted
## 古い版のセーブの本文を、今の版の形へ上げる（architecture.md 10 章）。
## 形を変えたら SaveFile.VERSION を 1 つ上げ、下の match に「その版 → 次の版」を足す。前の行は消さない。
## キーを足すだけなら版は上げない（無いキーは ProgressData が既定値にする）。


static func migrate(data: Dictionary, from_version: int) -> Dictionary:
	var body := data.duplicate(true)
	for version: int in range(from_version, SaveFile.VERSION):
		match version:
			_:
				pass  # まだ版 1 しかない
	return body
