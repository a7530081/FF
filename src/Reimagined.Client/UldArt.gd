extends RefCounted

# Builds Controls from the parsed ULD data of the game's own windows (data/ui/uld/<name>.json, textures under
# state/conversion-cache/ui/quest-windows/<name>/; docs/ui-windows.md). Standard-resolution PNGs only; the part rectangles
# are in that space. Only Image (type 2) and NineGrid (type 4) nodes are drawn here; text, buttons and list rows are built
# by the caller from the same node data. Lumina drops timelines, so alternate states are chosen by the caller.

static var _ulds := {}
static var _textures := {}

static func load_uld(root: String, uld_name: String) -> Dictionary:
    if _ulds.has(uld_name): return _ulds[uld_name]
    var path := root.path_join("data/ui/uld/%s.json" % uld_name)
    var result := {}
    if FileAccess.file_exists(path):
        var data = JSON.parse_string(FileAccess.get_file_as_string(path))
        if data is Dictionary:
            result = {"root": root, "data": data, "nodes": {}, "lists": {}, "textures": {}}
            for n in data.get("widget", {}).get("nodes", []): result.nodes[int(n.id)] = n
            for pl in data.get("partLists", []):
                var parts := {}
                for p in pl.parts: parts[int(p.index)] = p
                result.lists[int(pl.id)] = parts
            for t in data.get("textures", []): result.textures[int(t.id)] = t
    _ulds[uld_name] = result
    return result

static func available(uld: Dictionary) -> bool:
    return not uld.is_empty()

static func _image(uld: Dictionary, texture_id: int) -> Texture2D:
    var entry: Dictionary = uld.textures.get(texture_id, {})
    if entry.is_empty() or bool(entry.get("missing", false)): return null
    var path: String = uld.root.path_join(str(entry.png))
    if _textures.has(path): return _textures[path]
    var loaded: Texture2D = null
    if FileAccess.file_exists(path):
        var img := Image.load_from_file(path)
        if img != null: loaded = ImageTexture.create_from_image(img)
    _textures[path] = loaded
    return loaded

static func part(uld: Dictionary, list_id: int, index: int) -> AtlasTexture:
    var info: Dictionary = uld.lists.get(list_id, {}).get(index, {})
    if info.is_empty(): return null
    var sheet := _image(uld, int(info.texture))
    if sheet == null: return null
    var atlas := AtlasTexture.new()
    atlas.atlas = sheet
    atlas.region = Rect2(float(info.u), float(info.v), float(info.w), float(info.h))
    return atlas

static func part_size(uld: Dictionary, list_id: int, index: int) -> Vector2:
    var info: Dictionary = uld.lists.get(list_id, {}).get(index, {})
    return Vector2(float(info.get("w", 0)), float(info.get("h", 0))) if not info.is_empty() else Vector2.ZERO

static func image_rect(uld: Dictionary, list_id: int, index: int, rect: Rect2, flip_h := false, flip_v := false, alpha := 1.0) -> TextureRect:
    var texture := part(uld, list_id, index)
    if texture == null: return null
    var rectangle := TextureRect.new()
    rectangle.texture = texture
    rectangle.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
    rectangle.stretch_mode = TextureRect.STRETCH_SCALE
    rectangle.flip_h = flip_h
    rectangle.flip_v = flip_v
    rectangle.position = rect.position
    rectangle.size = rect.size
    rectangle.modulate.a = alpha
    rectangle.mouse_filter = Control.MOUSE_FILTER_IGNORE
    return rectangle

# partsType 1 nine-grid: nine consecutive parts (TL T TR / L C R / BL B BR); corners keep their natural size, edges and
# centre stretch between them.
static func frame_nine(uld: Dictionary, list_id: int, first: int, size: Vector2, alpha := 1.0) -> Control:
    var holder := Control.new()
    holder.size = size
    holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
    var sizes: Array = []
    for i in 9: sizes.append(part_size(uld, list_id, first + i))
    var left := float(sizes[0].x)
    var right := float(sizes[2].x)
    var top := float(sizes[0].y)
    var bottom := float(sizes[6].y)
    var xs := [0.0, left, size.x - right]
    var ws := [left, size.x - left - right, right]
    var ys := [0.0, top, size.y - bottom]
    var hs := [top, size.y - top - bottom, bottom]
    for row in 3:
        for col in 3:
            var piece := image_rect(uld, list_id, first + row * 3 + col, Rect2(xs[col], ys[row], maxf(ws[col], 0.0), maxf(hs[row], 0.0)), false, false, alpha)
            if piece != null: holder.add_child(piece)
    return holder

# partsType 0 nine-grid: one part sliced by the grid offsets.
static func slice_nine(uld: Dictionary, list_id: int, index: int, rect: Rect2, grid: Dictionary, alpha := 1.0) -> NinePatchRect:
    var texture := part(uld, list_id, index)
    if texture == null: return null
    var patch := NinePatchRect.new()
    patch.texture = texture
    patch.patch_margin_left = int(grid.get("left", 0))
    patch.patch_margin_right = int(grid.get("right", 0))
    patch.patch_margin_top = int(grid.get("top", 0))
    patch.patch_margin_bottom = int(grid.get("bottom", 0))
    patch.position = rect.position
    patch.size = rect.size
    patch.modulate.a = alpha
    patch.mouse_filter = Control.MOUSE_FILTER_IGNORE
    return patch

static func absolute_position(uld: Dictionary, id: int) -> Vector2:
    var n: Dictionary = uld.nodes.get(id, {})
    if n.is_empty(): return Vector2.ZERO
    var at := Vector2(float(n.x), float(n.y))
    if int(n.parent) != 0: at += absolute_position(uld, int(n.parent))
    return at

# Draws the Image / NineGrid nodes of the widget under `node_id` (children walked back to front), skipping the ids in
# `skip` (and everything below them). Nodes without a part (partList 0: filled by the client at run time) are skipped.
static func build_widget(uld: Dictionary, node_id: int, skip: Dictionary, target: Control, origin := Vector2.ZERO) -> void:
    var node: Dictionary = uld.nodes.get(node_id, {})
    var child := int(node.get("child", 0))
    var guard := 0
    while child != 0 and guard < 400:
        guard += 1
        var c: Dictionary = uld.nodes.get(child, {})
        if c.is_empty(): break
        if not skip.has(child):
            var at := absolute_position(uld, child) - origin
            var kind := int(c.type)
            if kind == 2 and int(c.get("partList", 0)) != 0:
                var rect := Rect2(at, Vector2(float(c.w) * float(c.scaleX), float(c.h) * float(c.scaleY)))
                var image := image_rect(uld, int(c.partList), int(c.part), rect, bool(c.get("flipH", false)), bool(c.get("flipV", false)), float(c.alpha) / 255.0)
                if image != null: target.add_child(image)
            elif kind == 4 and int(c.get("partList", 0)) != 0:
                var grid: Dictionary = c.get("grid", {})
                var rect := Rect2(at, Vector2(float(c.w), float(c.h)))
                var piece: Control
                if int(grid.get("partsType", 0)) == 1:
                    piece = frame_nine(uld, int(c.partList), int(c.part), rect.size, float(c.alpha) / 255.0)
                    piece.position = rect.position
                else:
                    piece = slice_nine(uld, int(c.partList), int(c.part), rect, grid, float(c.alpha) / 255.0)
                if piece != null: target.add_child(piece)
            elif kind == 1:
                build_widget(uld, child, skip, target, origin)
        child = int(c.get("next", 0))

# A component's button art (ButtonA nine-grid) as a flat StyleBoxTexture; null if the ULD is missing.
static func button_style(uld: Dictionary, list_id: int, index: int, grid: Dictionary, alpha := 1.0) -> StyleBoxTexture:
    var texture := part(uld, list_id, index)
    if texture == null: return null
    var style := StyleBoxTexture.new()
    style.texture = texture
    style.texture_margin_left = float(grid.get("left", 0))
    style.texture_margin_right = float(grid.get("right", 0))
    style.texture_margin_top = float(grid.get("top", 0))
    style.texture_margin_bottom = float(grid.get("bottom", 0))
    style.modulate_color = Color(1, 1, 1, alpha)
    return style
