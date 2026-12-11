"""Flat reconstruction of a ULD window from data/ui/uld/<name>.json.

Draws nodes at their position in the default state (first label of each label
holder, from the timeline parse merged in by tools/ui/uld_timeline.py: nodes
that the timeline hides in that label are skipped, default alpha is applied),
nine-grids sliced and stretched, text nodes as labelled
boxes, collision nodes as dashed red boxes, components expanded one level.
Output: evidence/ui/uld/<name>.png.  Usage: python tools/ui/uld_render.py [name ...]
"""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw

PROJECT = Path(__file__).resolve().parents[2]
DATA = PROJECT / "data/ui/uld"
OUT = PROJECT / "evidence/ui/uld"
NAMES = ["talk", "selectstring", "journalaccept", "journalresult", "todolist"]
BG = (70, 90, 110, 255)
STATE = {"default": True, "anchors": "flags"}  # --all draws every variant; --anchors lumina uses Lumina anchors


def chain(nodes, first):
    seen, out = set(), []
    while first and first in nodes and first not in seen:
        seen.add(first)
        out.append(nodes[first])
        first = nodes[first]["next"]
    return out


class Renderer:
    def __init__(self, doc):
        self.doc = doc
        self.tex = {t["id"]: Image.open(PROJECT / t["png"]).convert("RGBA") for t in doc["textures"] if not t["missing"]}
        self.lists = {p["id"]: p["parts"] for p in doc["partLists"]}
        self.comps = {c["id"]: c for c in doc["components"]}
        self.stats = {"image": 0, "nine": 0, "text": 0, "collision": 0, "component": 0, "bad": []}

    def part(self, list_id, index):
        parts = self.lists.get(list_id)
        if not parts or index >= len(parts):
            self.stats["bad"].append((list_id, index))
            return None
        p = parts[index]
        sheet = self.tex[p["texture"]]
        if p["u"] + p["w"] > sheet.width or p["v"] + p["h"] > sheet.height:
            self.stats["bad"].append((list_id, index, "outside texture"))
        return sheet.crop((p["u"], p["v"], p["u"] + p["w"], p["v"] + p["h"]))

    def nine(self, img, w, h, g):
        l, r, t, b = g["left"], g["right"], g["top"], g["bottom"]
        iw, ih = img.size
        xs = [0, l, iw - r, iw]
        ys = [0, t, ih - b, ih]
        ox = [0, l, max(l, w - r), w]
        oy = [0, t, max(t, h - b), h]
        out = Image.new("RGBA", (max(w, 1), max(h, 1)))
        for j in range(3):
            for i in range(3):
                sw, sh = xs[i + 1] - xs[i], ys[j + 1] - ys[j]
                dw, dh = ox[i + 1] - ox[i], oy[j + 1] - oy[j]
                if sw <= 0 or sh <= 0 or dw <= 0 or dh <= 0:
                    continue
                out.paste(img.crop((xs[i], ys[j], xs[i + 1], ys[j + 1])).resize((dw, dh)), (ox[i], oy[j]))
        return out

    def compose(self, list_id, first, w, h, alpha):
        """GridPartsType 1: nine parts (TL T TR / L C R / BL B BR), corners at natural size, edges and centre tiled."""
        imgs = [self.part(list_id, first + i) for i in range(9)]
        if any(i is None for i in imgs):
            return None
        lw, rw = imgs[3].width, imgs[5].width
        th, bh = imgs[1].height, imgs[7].height
        xs, ws = [0, lw, w - rw], [lw, max(w - lw - rw, 0), rw]
        ys, hs = [0, th, h - bh], [th, max(h - th - bh, 0), bh]
        out = Image.new("RGBA", (max(w, 1), max(h, 1)))
        for j in range(3):
            for i in range(3):
                cell, tile = (ws[i], hs[j]), imgs[j * 3 + i]
                if cell[0] <= 0 or cell[1] <= 0:
                    continue
                for ty in range(0, cell[1], tile.height):
                    for tx in range(0, cell[0], tile.width):
                        piece = tile.crop((0, 0, min(tile.width, cell[0] - tx), min(tile.height, cell[1] - ty)))
                        out.paste(piece, (xs[i] + tx, ys[j] + ty), piece)
        if alpha < 255:
            out.putalpha(out.getchannel("A").point(lambda a: a * alpha // 255))
        return out

    def draw_nodes(self, canvas, nodes, first, ox, oy, depth=0, dw=0, dh=0, pw=0, ph=0):
        for node in chain(nodes, first):  # ChildNodeId is the back-most sibling; Next walks toward the front
            if STATE["default"] and node.get("visibleDefault") is False:
                continue
            dprops = node.get("defaultProps") or {}
            if STATE["default"] and dprops.get("alpha") == [0]:
                continue
            a = node["anchor"] if STATE["anchors"] == "lumina" or "anchorFromFlags" not in node else node["anchorFromFlags"]
            nx, ny, w, h = node["x"], node["y"], node["w"], node["h"]
            # heuristic: a node that covers its parent's full width/height follows the parent's resize
            full_w = pw and node["x"] == 0 and node["w"] == pw
            full_h = ph and node["y"] == 0 and node["h"] == ph
            if (a["left"] and a["right"]) or full_w:
                w += dw
            elif a["right"]:
                nx += dw
            if (a["top"] and a["bottom"]) or full_h:
                h += dh
            elif a["bottom"]:
                ny += dh
            x, y = ox + nx, oy + ny
            kind = node["type"]
            cdw, cdh = w - node["w"], h - node["h"]
            if kind in (2, 4):
                if kind == 4 and node["grid"]["partsType"] == 1:
                    img = self.compose(node["partList"], node["part"], w, h, node["alpha"])
                    if img is not None:
                        canvas.paste(img, (x, y), img)
                        self.stats["nine"] += 1
                    continue_ = True
                    img = None
                else:
                    img = self.part(node["partList"], node["part"])
                if img is not None and w > 0 and h > 0:
                    if kind == 2:
                        img = img.resize((w, h))
                        if node["flipH"]:
                            img = img.transpose(Image.FLIP_LEFT_RIGHT)
                        if node["flipV"]:
                            img = img.transpose(Image.FLIP_TOP_BOTTOM)
                        self.stats["image"] += 1
                    else:
                        img = self.nine(img, w, h, node["grid"])
                        self.stats["nine"] += 1
                    if STATE["default"] and dprops.get("alpha") and dprops["alpha"][0] < 255:
                        img = img.copy()
                        img.putalpha(img.getchannel("A").point(lambda v: v * dprops["alpha"][0] // 255))
                    canvas.paste(img, (x, y), img)
            elif kind == 3:
                d = ImageDraw.Draw(canvas)
                d.rectangle((x, y, x + w, y + h), outline=(255, 215, 0, 255))
                t = node["text"]
                label = t["addonText"] or f"text#{t['textId']} {t['size']}px {t['alignmentName']}"
                d.text((x + 2, y + 1), label[:60], fill=(255, 255, 0, 255))
                self.stats["text"] += 1
            elif kind == 8:
                d = ImageDraw.Draw(canvas)
                for k in range(0, max(w, 1), 8):
                    d.line((x + k, y, x + min(k + 4, w), y), fill=(255, 60, 60, 255))
                    d.line((x + k, y + h, x + min(k + 4, w), y + h), fill=(255, 60, 60, 255))
                self.stats["collision"] += 1
            elif kind >= 1000 and kind in self.comps and depth < 1:
                comp = self.comps[kind]
                cn = {n["id"]: n for n in comp["nodes"]}
                root = next((n for n in comp["nodes"] if n["parent"] == 0), None)
                if root:
                    self.stats["component"] += 1
                    self.draw_nodes(canvas, cn, root["child"], x, y, depth + 1, w - root["w"], h - root["h"], root["w"], root["h"])
                ImageDraw.Draw(canvas).rectangle((x, y, x + w, y + h), outline=(80, 255, 80, 255))
                ImageDraw.Draw(canvas).text((x + 2, y + 1), f"comp{kind}:{comp['typeName']}", fill=(80, 255, 80, 255))
            if node["child"] and kind == 1:
                self.draw_nodes(canvas, nodes, node["child"], x, y, depth, cdw, cdh, node["w"], node["h"])


def render_stack(name, doc):
    """ToDoList-style widgets lay row templates over each other at y=0 (the client positions them), so draw each
    top-level component template on its own row instead."""
    r = Renderer(doc)
    items = [n for n in doc["widget"]["nodes"] if n["type"] >= 1000]
    W = max(n["w"] for n in items) + 20
    H = sum(max(n["h"], 24) + 14 for n in items) + 10
    canvas = Image.new("RGBA", (W, H), BG)
    y = 6
    for n in items:
        stub = dict(n, x=0, y=0, next=0, child=0)
        r.draw_nodes(canvas, {1: stub}, 1, 10, y)
        y += max(n["h"], 24) + 14
    return canvas, r


def render(name):
    doc = json.loads((DATA / f"{name}.json").read_text("utf-8"))
    if name == "todolist":
        canvas, r = render_stack(name, doc)
        OUT.mkdir(parents=True, exist_ok=True)
        canvas.save(OUT / f"{name}.png")
        print(name, canvas.size, r.stats)
        return
    nodes = {n["id"]: n for n in doc["widget"]["nodes"]}
    root = next(n for n in doc["widget"]["nodes"] if n["parent"] == 0)
    W, H = max(root["w"], 64), max(root["h"], 64)
    # extend the canvas to cover every top-level extent
    for n in doc["widget"]["nodes"]:
        W, H = max(W, n["x"] + n["w"]), max(H, n["y"] + n["h"])
    canvas = Image.new("RGBA", (W + 10, H + 10), BG)
    r = Renderer(doc)
    r.draw_nodes(canvas, nodes, root["child"], 0, 0)
    OUT.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT / f"{name}.png")
    print(name, canvas.size, {k: v for k, v in r.stats.items()})


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--all" in args:
        STATE["default"] = False
        args.remove("--all")
    if "--anchors" in args:
        i = args.index("--anchors")
        STATE["anchors"] = args[i + 1]
        del args[i:i + 2]
    for n in args or NAMES:
        render(n)


def parts_sheet(name):
    """evidence/ui/uld/<name>-parts.png: every part of every part list, labelled list:index (scaled to <=272 wide)."""
    doc = json.loads((DATA / f"{name}.json").read_text("utf-8"))
    r = Renderer(doc)
    cells = []
    for pl in doc["partLists"]:
        for p in pl["parts"]:
            img = r.part(pl["id"], p["index"])
            if img is not None and p["w"] and p["h"]:
                k = min(1, 272 / p["w"])
                cells.append((f"{pl['id']}:{p['index']} {p['w']}x{p['h']}", img.resize((max(1, int(p["w"] * k)), max(1, int(p["h"] * k))))))
    cols, cw = 4, 290
    rows, y, ys = [], 0, []
    for i in range(0, len(cells), cols):
        row = cells[i:i + cols]
        rh = max(c[1].height for c in row) + 16
        rows.append((row, y, rh))
        y += rh
    sheet = Image.new("RGBA", (cols * cw, y + 4), BG)
    d = ImageDraw.Draw(sheet)
    for row, ry, rh in rows:
        for i, (label, img) in enumerate(row):
            d.text((i * cw + 4, ry + 1), label, fill=(255, 255, 0, 255))
            sheet.paste(img, (i * cw + 4, ry + 14), img)
    sheet.save(OUT / f"{name}-parts.png")
