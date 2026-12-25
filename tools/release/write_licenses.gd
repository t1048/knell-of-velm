extends SceneTree
## Godot 本体と組み込み部品の著作権表示・許諾の文を 1 つの UTF-8 テキストに書き出す。

const DEFAULT_OUT := "build/KnellOfVelm/THIRD_PARTY_LICENSES.txt"
const TIMEOUT_SEC := 30.0
const RULE := "========================================================================"
const SUB_RULE := "------------------------------------------------------------------------"

var _done: bool = false


func _initialize() -> void:
	create_timer(TIMEOUT_SEC).timeout.connect(_on_timeout)
	_write.call_deferred()


func _on_timeout() -> void:
	if _done:
		return
	_done = true
	printerr("ERROR: write_licenses timed out")
	quit(1)


func _get_arg(prefix: String, fallback: String) -> String:
	var args: Array[String] = []
	for a: String in OS.get_cmdline_user_args():
		args.append(a)
	for a: String in OS.get_cmdline_args():
		args.append(a)
	for arg: String in args:
		if arg.begins_with(prefix):
			return arg.substr(prefix.length())
	return fallback


func _write() -> void:
	var raw_out := _get_arg("--out=", DEFAULT_OUT)
	var repo_root := ProjectSettings.globalize_path((get_script() as Script).resource_path).get_base_dir().path_join("../..").simplify_path()
	var out_path := raw_out if raw_out.is_absolute_path() else repo_root.path_join(raw_out)
	DirAccess.make_dir_recursive_absolute(out_path.get_base_dir())

	var lines := PackedStringArray()
	lines.append("THIRD-PARTY LICENSES — 沈鐘のヴェルム (Knell of Velm)")
	lines.append(RULE)
	lines.append("")
	lines.append("Godot Engine License")
	lines.append(SUB_RULE)
	lines.append(Engine.get_license_text().strip_edges())
	lines.append("")
	lines.append(RULE)
	lines.append("Components and Copyright Notices")
	lines.append(RULE)
	lines.append("")

	var copyrights: Array[Dictionary] = Engine.get_copyright_info()
	for entry: Dictionary in copyrights:
		var comp_name := String(entry.get("name", "")).strip_edges()
		lines.append(comp_name)
		var parts: Variant = entry.get("parts", [])
		if parts is Array:
			for part_var: Variant in parts as Array:
				if not (part_var is Dictionary):
					continue
				var part := part_var as Dictionary
				var files_var: Variant = part.get("files", PackedStringArray())
				var files := PackedStringArray(files_var) if (files_var is PackedStringArray or files_var is Array) else PackedStringArray()
				if not files.is_empty() and not (files.size() == 1 and files[0] == "*"):
					lines.append("  Files: " + ", ".join(files))
				var holders_var: Variant = part.get("copyright", PackedStringArray())
				var holders := PackedStringArray(holders_var) if (holders_var is PackedStringArray or holders_var is Array) else PackedStringArray()
				for holder: String in holders:
					lines.append("  Copyright (c) " + holder)
				var lic := String(part.get("license", "")).strip_edges()
				if lic != "":
					lines.append("  License: " + lic)
		lines.append("")

	lines.append(RULE)
	lines.append("License Texts")
	lines.append(RULE)
	lines.append("")

	var license_info: Dictionary = Engine.get_license_info()
	var names := PackedStringArray()
	for key: Variant in license_info.keys():
		names.append(String(key))
	names.sort()
	for lic_name: String in names:
		lines.append(lic_name)
		lines.append(SUB_RULE)
		lines.append(String(license_info[lic_name]).strip_edges())
		lines.append("")

	var body := "\n".join(lines).replace("\r\n", "\n") + "\n"
	var file := FileAccess.open(out_path, FileAccess.WRITE)
	if file == null:
		printerr("ERROR: cannot write license file: " + out_path)
		_done = true
		quit(1)
		return
	file.store_string(body)
	file.close()
	var total_lines := body.count("\n")
	print("THIRD_PARTY_LICENSES written: %d lines, %d components, %d licenses -> %s" % [
		total_lines, copyrights.size(), names.size(), out_path])
	_done = true
	quit(0)
