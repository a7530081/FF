extends SceneTree
# Headless, main thread (Image.compress(S3TC) on a worker crashed Godot 4.7.2 once).
# Usage: godot --headless --path src/Reimagined.Client --script <this> -- <list.json> <out-report.json>
# list.json: [{"png": abs png path, "out": abs .res path}, ...]. Each PNG is converted to RGBA8, gets mipmaps, is
# compressed with S3TC from RGBA channels (BC3/DXT5: the alpha height is kept) and saved as an Image .res like the
# existing shared/textures-godot caches (ResourceSaver.FLAG_COMPRESS).
func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var list: Array = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var done := 0
	var skipped := 0
	var failed: Array = []
	var bytes_rgba := 0
	var bytes_bc3 := 0
	var t0 := Time.get_ticks_msec()
	for entry in list:
		if FileAccess.file_exists(entry.out):
			skipped += 1
			continue
		var image := Image.load_from_file(entry.png)
		if image == null or image.is_empty():
			failed.append(entry.png)
			continue
		image.convert(Image.FORMAT_RGBA8)
		image.generate_mipmaps()
		bytes_rgba += image.get_data().size()
		if image.compress_from_channels(Image.COMPRESS_S3TC, Image.USED_CHANNELS_RGBA) != OK or image.get_format() != Image.FORMAT_DXT5:
			failed.append(entry.png + " (format " + str(image.get_format()) + ")")
			continue
		bytes_bc3 += image.get_data().size()
		DirAccess.make_dir_recursive_absolute(entry.out.get_base_dir())
		var tmp: String = entry.out + ".tmp.res"
		if ResourceSaver.save(image, tmp, ResourceSaver.FLAG_COMPRESS) != OK:
			failed.append(entry.png + " (save)")
			continue
		DirAccess.rename_absolute(tmp, entry.out)
		done += 1
	var report := {"baked": done, "alreadyThere": skipped, "failed": failed, "rgba8MipBytes": bytes_rgba, "bc3MipBytes": bytes_bc3,
		"seconds": (Time.get_ticks_msec() - t0) / 1000.0}
	FileAccess.open(args[1], FileAccess.WRITE).store_string(JSON.stringify(report))
	print(JSON.stringify(report))
	quit(0 if failed.is_empty() else 1)
