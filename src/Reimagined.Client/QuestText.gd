extends RefCounted

# Player-name macro in quest text. Two data forms carry it (checked on all 1,040 scene files and 3,807 raw-macro rows):
#  - scene files (data/story/scenes/<id>.json): the macro is written as the tag "<29>" in `text` (1,887 occurrences; the other tags
#    <28> <48> <08> <1a> <49> <09> <20> are other SeString macros and stay as they are);
#  - quest tables (data/story/msq/quests/<id>.json, `text.*[]` rows, also the journal lines of the offer window): the macro is
#    "〔…〕" and the row's `rawHex` holds the bytes. Macro type 0x29 with argument `EB 02` is the player-name macro (1,952 of 1,954
#    type-0x29 macros; the other two use `EA 02` and are left alone). Counting macros other than line breaks (0x10) and 0x48 style
#    pairs, 3,805 of 3,807 rows have as many macros as "〔…〕" (the 13 rows with a 0x48 pair are among them); the two rows of quest
#    69304 (two 0x1A macros without placeholder) do not and are left unchanged unless every macro is a player-name macro.
# That EB 02 and "<29>" are the player's own name is read from the contexts ("我記得是叫〔…〕。"), not from a published macro
# table: unverified in the strict sense. Server-supplied strings carry no raw bytes and are not touched.
#
# Main sets `player_name` from the career's displayName.

const PLACEHOLDER := "〔…〕"
const SCENE_TAG := "<29>"
const TYPE_PLAYER := 0x29
const TYPE_STYLE := 0x48
const TYPE_NEWLINE := 0x10

static var player_name := ""

# Macros other than line breaks and style pairs, in order: [{player: bool}], or null when the bytes do not parse.
static func _macros(raw_hex: String):
    if raw_hex.is_empty() or raw_hex.length() % 2 != 0: return null
    var bytes := raw_hex.hex_decode()
    var found: Array = []
    var i := 0
    while i < bytes.size():
        if bytes[i] != 2:
            i += 1
            continue
        if i + 2 >= bytes.size(): return null
        var kind := int(bytes[i + 1])
        var length := int(bytes[i + 2])
        if length >= 0xF0 or i + 3 + length > bytes.size(): return null
        if kind != TYPE_NEWLINE and kind != TYPE_STYLE:
            found.append({"player": kind == TYPE_PLAYER and length >= 2 and int(bytes[i + 3]) == 0xEB and int(bytes[i + 4]) == 0x02})
        i += 3 + length
    return found

# A quest-table row ({text, rawHex}) or a bare string.
static func fill_entry(entry) -> String:
    if not entry is Dictionary: return str(entry)
    var text := str(entry.get("text", ""))
    if player_name.is_empty() or not text.contains(PLACEHOLDER): return text
    var macros = _macros(str(entry.get("rawHex", "")))
    if macros == null or macros.is_empty(): return text
    var parts := text.split(PLACEHOLDER)
    var slots := parts.size() - 1
    var all_player: bool = macros.all(func(m): return m.player)
    if slots != macros.size() and not all_player: return text
    var out := parts[0]
    for s in slots:
        out += (player_name if all_player or bool(macros[s].player) else PLACEHOLDER) + parts[s + 1]
    return out

# A line of a scene file.
static func fill_scene(text: String) -> String:
    if player_name.is_empty() or not text.contains(SCENE_TAG): return text
    return text.replace(SCENE_TAG, player_name)
