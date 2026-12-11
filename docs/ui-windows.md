# Quest dialogue windows from the game's own ULD

Status 2026-12-05: data and assets only. **Nothing here has been shown in the game client**; the reconstructions in `evidence/ui/uld/` are flat Python/PIL drawings of the parsed data. Binding in `SceneWindow.gd` is another agent's work.

## Method and files

- Parser: the project's existing Lumina route (`tools/engine_route/AssetBridge --uld`, see `tools/engine_route/UI-EXPORT.md`; the same call `prepare_window_art.py` and `prepare_target_hud.py` use). No second ULD parser was written. `tools/ui/uld_export.py` runs it against `D:/Download/FINAL FANTASY XIV TC/game/sqpack` and normalises the result into `data/ui/uld/<name>.json` (textures, part lists with u/v/w/h, widget node tree, components with their nodes, Addon text resolved from the local TC `Addon` sheet, nj4h96 index rows incl. `_hr1`).
- Textures: decoded by the same AssetBridge (standard resolution, RGBA, UVs are in this space) into `state/conversion-cache/ui/quest-windows/<name>/*.png` (already outside Git through `state/conversion-cache/`). The nj4h96 pack already has converted PNGs for every one of them and for the `_hr1` (2x) variants; the JSON records those paths (`textures[].pack.standard/hr1.packConverted`, all verified to exist under `D:/Download/nj4h96/`). For a high-resolution client multiply all part rectangles by 2 and use the `_hr1` PNG.
- Check: `tools/ui/uld_render.py` writes `evidence/ui/uld/<name>.png` (flat reconstruction) and `<name>-parts.png` (every part, labelled `partList:index`).
- ULD files are in the installed sqpack but only `talk`, `journalaccept`, `journalresult`, `todolist` are named in the nj4h96 index (`raw/uld/ffxiv/060000/...`). `selectstring.uld` is in the sqpack, not in the index.

Node conventions used (Lumina): node types 1 Res, 2 Image, 3 Text, 4 NineGrid, 8 Collision, >=1000 Component (id = component id). Siblings: `child` is the back-most sibling and `next` walks toward the front (verified by the reconstructions: this order puts the window frame behind its content). Text colour is stored A<<24|B<<16|G<<8|R. Alignment names follow the usual 0 TopLeft ... 8 BottomRight table (assumption). Component type names are only given where the node data confirms them (1 Button, 2 Window, 3 CheckBox, 9 List, 13 ScrollBar, 14 ListItem); others are `Unknown`.

NineGrid with `partsType 1` (the window frame) takes nine consecutive parts starting at `part` in the order TL T TR / L C R / BL B BR, corners at natural size, edges and centre tiled. `partsType 0` slices one part by the `grid` offsets and stretches the centre.

## Status summary

| Window | ULD | Status | Textures | Parts | Nodes (widget + component) |
|---|---|---|---|---|---|
| Talk | ui/uld/talk.uld | parsed, reconstruction coherent (variants overlap) | 3 | 13 | 21 + 3 |
| SelectYesno | none by name; structural candidate = pack member 921bfd49_3_000068086a80 | **candidate** (name hash unconfirmed) | see data/ui/uld/selectyesno.json | - | 1 widget + components |
| SelectString | ui/uld/selectstring.uld | parsed, coherent | 14 | 28 | 4 + 43 |
| JournalAccept | ui/uld/journalaccept.uld | parsed, coherent | 8 | 108 | 48 + 118 |
| JournalResult | ui/uld/journalresult.uld | parsed, mostly coherent | 7 | 86 | 39 + 104 |
| ToDoList | ui/uld/todolist.uld | parsed, row templates only | 2 | 44 | 13 + 96 |

Unique textures over all windows: 25 (34 references). Parts: 279. Nodes: 125 widget + 364 component.

## Talk (`ui/uld/talk.uld`, data/ui/uld/talk.json)

Textures: `Talk.tex` (324x36), `Talk_Basic.tex` (544x432), `Talk_Other.tex` (544x864). Window 680x180, anchored bottom centre in the ULD (widget x 500, y 950 on a 1000-unit alignment grid).
Not shared with other windows (own art). `Talk_Speed.tex` exists in the index but Talk.uld does not reference it.

How the client should build it (node ids in the widget):
- Frame variants: node 10 (68,18,544x144) stacks full-size images; they are alternates switched by timeline 5 on node 10 (see Timelines below). Part lists 2 and 3 (see `talk-parts.png`): 2:0 smooth cream box, 2:1 ragged cream box, 2:2 light-streak overlay, 3:0 blue box, 3:1 spiky cream, 3:2/3:3 torn cream, 3:4 pale blue, 3:5 dark rounded box, 3:6 thin dark bar (28 high). Default variant (from the timeline, section Timelines): label 101 = node 13 = part 2:0, the smooth cream box. The other labels select the other nodes (table below). Image nodes 11, 13..20 map to 2:2, 2:0, 3:1..3:5, 2:1, 3:0 (node 11 = 2:2, 13 = 2:0, 14 = 3:1, 15 = 3:2, 16 = 3:3, 17 = 3:4, 18 = 3:5, 19 = 2:1, 20 = 3:0).
- Speaker name plate: NineGrid node 12 (part 1:0, 288x36, grid left 50 right 1) at (18,0) inside node 10, i.e. the dark smear behind the name. Speaker name text: node 2 (60,2, 556x36), white, 18 px, left aligned.
- Body text: node 3 (62,42, 556x90), black, 18 px, top-left, line spacing 28.
- Nodes 4, 5, 6: three 9 px black labels at (62,34), 56x9, text id 0, no timeline (always shown, empty text). Purpose **still unknown**; a furigana/ruby line is only a hypothesis. Leave unused.
- Next-page arrow: node 7 (614,104, 20x24) holds node 8 = part 1:1 (16x24 diamond, the "more" marker) and node 9 = part 1:2 (16x24 loop arrows). Timeline 2 (container node 7): label 101 hides both; label 102 (frames 11-36) shows node 8 (1:1) bobbing, position (2,0) -> (2,3) -> (2,0) at frames 11/18/29, then jump to 102 at frame 36 (a loop). So 1:1 is the next-page arrow with a 3 px bob; labels 103..109 rotate node 9 (1:2) 0 -> 2pi with loop periods 16, 31, 46, 61, 91, 121 and 181 frames (purpose of 1:2 and the rotation variants unknown).
- Component 1001 (Window type, header true, no close button) is only the click area (two collision nodes, 144x144 stretched to 680x180).

## SelectYesno

No ULD with this name can be read: `ui/uld/selectyesno.uld` (jamcrc of the lower-cased path = c071e1db) is absent from the sqpack (FileNotFound) and from the pack index; many name variants were tried (see Gaps). The pack naming is incomplete (SelectOk, hash 58eac5f0, exists in the sqpack but is unnamed in the pack), so a missing name does not mean a missing file. A structural search of every raw ULD in the pack (work/uld/scan_unnamed.py, scan2.py; results work/uld/unnamed-scan.json, scan2.json) found one match:

- Candidate: pack member `921bfd49_3_000068086a80` (raw/uld/ffxiv/060000/921bfd49_3_000068086a80.uld). Widget 400x256; text node (28,22, 344x174, 14 px, text id 0 = filled by code); two ButtonA buttons 128x28 at (50,206) and (210,206) with Addon 576 (是) and 577 (否); a 28x28 CircleButtons button at (356,205) (draws as a gear; purpose unknown); a Window component. SelectOk has the same 400x256 root and text box with one 140x28 button at (130,206) and no circle button, which is what a yes/no variant of the same family looks like.
- Status: structural identification, high structural confidence, **name hash unconfirmed**. Not an official path; labelled `parsed-candidate` in data/ui/uld/selectyesno.json (built by tools/ui/uld_unnamed.py, textures copied to state/conversion-cache/ui/quest-windows/selectyesno/). Replace it if the real file is ever found.
- Weaker candidates: 6b12ab48 (576/577, GearSetList list item, 420x200), 598b43d0 and 908d3793 (576/577 with a List component).
- Render: evidence/ui/uld/selectyesno.png.

## SelectString (`ui/uld/selectstring.uld`, 360x262)

Textures (14): `ScrollBarA`, `ListItemA`, `ListA`, `WindowA_BgNormal_{Corner,H,HV,V}`, `WindowA_BgSelected_{Corner,H,HV,V}`, `WindowA_Button`, `WindowA_Gradation`, `WindowA_Line`.
Shared: the WindowA frame/title strip/line are the same family the project already resolved for armouryboard, journal and mountnotebook (`evidence/client/collection-windows/window-sources.json`, `windowa`). `WindowA_Button` has identical bytes (sha256) in JournalAccept and JournalResult. ScrollBarA/ListItemA/ListA are also in the journal window's cache (`state/conversion-cache/ui/windows/journal`).

Client build:
- Window shell: widget node 4 = component 1010 (Window, close button true, header true), full size 360x262. Its frame is two nine-grids using part list 4 (normal, alpha 255) and part list 5 (selected overlay, alpha 127), compose mode, offsets 64/32/32/32; title strip is NineGrid part 8:0 (WindowA_Line, 124x4 at (10,33) inside the 144-wide template, left/right 12).
- Prompt text: node 2 (22,21, 320x68), 23 px.
- Choice list: node 3 = component 1006 (List) at (22,99), 320x136, row template component 1004 (ListItem, 248x22, `Toggle` false) with two arrow buttons 1005 (248x32) at the top and bottom and the scrollbar 1003 (8x248) at x 248. Row hover art: `ListItemA` (part list 2, 64x22 x2) and `ListA`. Row labels come from the text nodes inside 1004.
- No separate yes/no buttons: choices are rows.

## JournalAccept (`ui/uld/journalaccept.uld`, 496x505)

Textures (8): `ButtonA`, `Journal_Detail`, `ScrollBarC`, `IconA_Frame`, `AreaMap`, `ToolTipS`, `Journal_Frame`, `WindowA_Button`.
Shared: seven of the eight (all but `ScrollBarC`) are also in JournalResult with identical sha256; `IconA_Frame` is also in ToDoList; `WindowA_Button` is also in SelectString. The ornate frame is `Journal_Frame` (part list 9), not the WindowA frame.

Client build (widget node ids):
- Frame: nine-grid 46 (part 8:4 of Journal_Detail, 496x475 body panel) behind, ornate border = nodes 12..27 (parts of list 9: corner and edge pieces; 9:10/9:11 are the side nine-grids 12 and 13, 9:0, 9:1, 9:2, 9:3, 9:4, 9:5, 9:6, 9:9 corners/crest pieces), parchment fill image node 32 (part list 0 = dynamic, set by the client), separator lines 35 and 42 (part 8:0, 382x4).
- Quest-type icon: node 4 (32x32, empty part list, supplied at runtime) with glow nodes 5 and 6; level/number: node 7 holds text 8 (20 px centred, 60x29) over image 9 (part 10:10 badge).
- Quest title: text node 34 (74,72, 340x50), 18 px, top centred. Condition message: text 29 (402x50, 18 px) using Addon 479 無法接受任務，沒有滿足以下條件。; text 30 (14 px) and 31 (18 px) are the body lines.
- Detail panel: component 1009 (394x173, 54 nodes) = summary/objective/reward text with Addon labels 543 概要, 462 目的, 3160 指令; sibling text nodes in the widget carry 463 報酬 (29), 102243 基礎報酬 (30), 471 額外獎勵 (38), 465 選項 (43), 476 履歷摘要 (51), 2835 參加條件 (24) and 2836 訊息 (20) as headers; "no reward" text node 37 = Addon 5479 無報酬。
- Reward item slots: component 1007 (IconA_Frame parts 4:0, 4:16, 4:26 and a 12 px right-aligned count) is the single item slot template; the client instances it per reward (the ULD does not contain a fixed number of slots). 1015 (ToolTipS) is the hover tag.
- Buttons: two instances of component 1001 (Button, `ButtonA` part 1:0, 140x28, centred 12 px label): node 44 at (72,0) = Addon 460 接受 (accept), node 45 at (252,0) = Addon 461 取消 (decline), inside node 43 (16,443).
- Close button: component 1017 (Journal_Frame part 9:7 plus WindowA_Button 10:0) at (440,18). Scrollbar: 1006 (ScrollBar, vertical, margin 16) at (455,125) for long text.
- Empty part lists (id 0) on image nodes 4-6 and a few component nodes mean the client supplies the image (quest icon).

## JournalResult (`ui/uld/journalresult.uld`, 496x350)

Textures (7): `ButtonA`, `IconA_Frame`, `AreaMap`, `Journal_Detail`, `ToolTipS`, `Journal_Frame`, `WindowA_Button`, all byte-identical to the same files in JournalAccept. Same shell as JournalAccept (node tree is the accept tree with the condition text removed and a shorter body); ornate frame part list 7, separators 31 and 35.
- Reward panel: component 1005 (394x173, same 54-node design as accept 1009); item slots = component 1003 (IconA_Frame template with count text); no-reward text node 33 (Addon 5479).
- Buttons: component 1001 twice, nodes 37 and 38 (same positions as accept). Instance text ids from the node data: node 37 = Addon 472 完成 (complete), node 38 = Addon 461 取消 (decline/cancel). Close button: component 1013.
- Component 1002 (160x256 at (453,0), type 18) is a side panel that extends outside the 496 width; its purpose is unknown.

## ToDoList (`ui/uld/todolist.uld`, 400x80 template)

Textures (2): `ToDoList` and `IconA_Frame`. Not a framed window: the widget places twelve row templates at (0,0) and the client positions them. Templates (component id, size): 1008/1009 quest category row with progress bar (ToDoList parts 2:2..2:5, 400x22), 1003 sub-objective row with clock icon (2:20, 2:21, text 3920 額外獎勵), 1005 main quest block (400x80), 1007 and 1013 (32 high) detail lines, 1004 (38), 1006 (select highlight, parts 2:6, 2:7, 2:16, 180x16 nine-grids), 1011 separator (2:8, 276x12), 1012 (27, 18 px counter text), 1010 (small icon 40x40, 2:14), 1014 CheckBox (84x48, parts 2:11..2:13, for the collapse toggle), 1002 (IconA_Frame 40 px icon frames 1:0, 1:16, 1:17). All text nodes have text id 0 (filled at runtime) except 3920.
`todolist-parts.png` and the stacked reconstruction `evidence/ui/uld/todolist.png` show each template on its own row.

## Timelines (tools/ui/uld_timeline.py, 2026-12-05)

Provenance: the ULD timeline format was reversed from the raw bytes (AssetBridge `--raw` of each file, copied to work/uld/) and checked by size arithmetic (zero mismatches in the five files) and against Lumina's JSON (0 differences in geometry, flags and timelineId over 24, 47, 166, 143 and 109 compared nodes; scaleX/scaleY differ on a handful of nodes in the three larger files, not investigated, probably float representation). Output: data/ui/uld/<name>.timeline.json for talk, selectstring, journalaccept, journalresult and todolist; the matching <name>.json gains `flagBits`, `anchorFromFlags`, `visibleDefault`, `defaultProps` (Lumina's `anchor` and `flagsRaw` are left as is). If uld_export.py is rerun, rerun uld_timeline.py to re-merge.

Format: header `uldh0100` -> two atkh blocks; offsets in atkh: assets, parts, components, timelines, widgets. Node base header 0x58 bytes (x,y i16 at +44/+46, w,h u16 at +48/+50, rotation f32 +52, scale f32 +56/+60, origin i16 +64/+66, priority u16 +68, flags u8 +70, multiply 3xi16 +72, add 3xi16 +78, alpha u8 +84, timelineId u16 +86). Timeline = frame sets (start, end) + key groups (usage: position 0, rotation 1, scale 2, alpha 3, node colour 4, part id/text 5; payload Float1/2/3, Byte1, UShort1, UInt1, Color, Label) with a 16-byte keyframe header (frame, size, interp, accel, decel). A Label keyframe is u16 label, u8 behaviour (1 stop, 2 jump to a label = loop), u8 jump-to.

Visibility rule (inferred, consistent over the five files, not runtime verified): a node whose timeline has frame sets is shown only while the current frame lies in one of them; a node without frame sets is always shown. The current frame is the start frame of the active label of the nearest label-holding ancestor (the first label is the default).

Flags: the high nibble holds the anchors (0x10 top, 0x20 bottom, 0x40 left, 0x80 right), not the low nibble Lumina decodes (low nibble 0x03 is set on every node). Evidence: journal ornaments 0x13 vs 0x23 (top vs bottom), list arrows 0xd3/0xe3, scrollbar 0xb3 (top+bottom), button text 0xc3 (left+right). Lumina's `Visible=false` on every node is not trustworthy. Confidence moderate. uld_render.py now uses these anchors (`--anchors lumina` restores Lumina's) and the default state (`visibleDefault`, `defaultProps.alpha`; `--all` draws every variant). The change only touched the SelectString title text area; journalaccept renders pixel-identically.

Answers to the open questions:

| Question | Answer | Confidence |
|---|---|---|
| Talk default frame | timeline 5 on node 10, labels 101..109 at frames 1,10,20,30,40,50,60,70,81. Label 101 shows node 13 = part 2:0 (smooth cream box), the first/default label and the node with flag 0xf3 | medium-high |
| Label selecting the others | 102 node 11 (2:2 light streak), 103 node 14 (3:1), 104 node 15 (3:2), 105 node 16 (3:3), 106 node 17 (3:4), 107 node 18 (3:5 dark box), 108 node 19 (2:1), 109 node 20 (3:0 blue). Name plate node 12 alpha: 255 in 101, 191 in 102, 255 in 103-106, hidden in 107, 255 in 108-109. Which game event selects which label is not in the ULD | high for the mapping, unknown for the trigger |
| Nodes 4/5/6 (9 px labels) | black, (62,34), 56x9, no timeline, text id 0, always shown. Purpose unknown | unknown |
| Part 1:1 and blink | next-page arrow: container node 7 label 101 hidden, label 102 (frames 11-36) shows node 8 (1:1), position (2,0)->(2,3)->(2,0) at frames 11/18/29, jump 102 at frame 36 (a 3 px bob, not a visibility blink). Labels 103-109 rotate node 9 (1:2) with loops of 16,31,46,61,91,121,181 frames | medium |
| WindowA_Button (close button, comp 1017; ButtonA is comp 1001 in journalaccept) | no part-id changes; states are tint and offset only. Labels 1 normal; 2 hover (add ramps 0->16 for ButtonA, 0->80 for the close button over 2 frames); 3 pressed (text y+1, nine-grid y+1, add 16/80); 7 disabled (alpha 178, multiply 50; text 153/80); 6 add 16/80; 4 release (add ramps back to 0). ButtonA keyframes at 1, 11, 18, 27, 37, 47 for labels 1, 2, 3, 7, 6, 4 | medium-high |
| JournalResult component 1002 | type 18, 160x256 at (453,0), data dwords 4,3,2; three Image nodes with an empty part list (0:0): node 2 at (59,229) 96x24, nodes 3 and 4 full size; no timelines, no text. A runtime-image holder; what it shows is unknown | low |

## Gaps and limits

- SelectYesno: no ULD by name (c071e1db absent from sqpack and pack; tried selectyesno, selectyesnocountitem, selectyesnoitem, selectyesnoexp, selectyesnomulti, selectokcancel, selectokay, yesno, selectyesno_, confirm and brute-force combinations). A structural candidate is adopted as `parsed-candidate` (above). Its gear button and the 6b12ab48 alternatives are unverified.
- Lumina exposes only the first widget and drops timelines/keyframes; the raw parser (tools/ui/uld_timeline.py) now supplies them (section Timelines). All five files hold exactly one widget. Renders show the default state; `Rotation` is not applied by the renderer. The client does not yet play the timelines.
- Anchors: the renderer resizes components by the node anchors plus a heuristic (a child filling its parent's width/height follows the parent). Lumina's anchor flags were not validated against another parser. The Window component of SelectString only came out right with the heuristic.
- Unknown component types (type ids 0, 15, 18..21, plus Lumina "Unknown") in the journal windows and ToDoList: 36 in total over SelectString and the three journal-family windows, listed with their node data in the JSON; roles above are inferred from content (text ids, parts) and not verified.
- Still unverified: the three 9 px Talk labels, which game event selects each Talk frame label and which arrow label (103-109) applies, the role of part 1:2, JournalResult component 1002's content, the meaning of flag bits 0x01/0x02/0x08, and every timeline reading above against a running client (inferred from data only).
- Text colours and sizes are the ULD defaults; the client's font is not the game font.
- Index queries run (read-only, single-path): `ui/uld/{talk,selectyesno,selectstring,journalaccept,journalresult,todolist}.uld` exact; `%ui/uld/%select%`, `%yesno%`, `%yes%`, `%dialog%`, `%talk%`, `%journal%`; texture rows for `ui/uld/talk%`, `windowa_line%`, `todolist%`, `journal_%`, `buttona%` plus each referenced texture and its `_hr1` (all 25 present, all with `_hr1`). Index result: selectyesno and selectstring have no rows.
- Not done: confirming the SelectYesno hash, playing timelines in the client, the high-resolution client scale, any binding in the client.
