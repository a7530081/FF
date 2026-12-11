"""Parse the saved official TC job guide pages (work/official_guide/raw/*.html).

Reference extraction only. Output: data/jobs/reference/official-guide/<abbr>.json + index.json.
Image URLs are recorded but never downloaded.
"""
import re, json, html, sys, os, datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "work/official_guide/raw"
OUT = ROOT / "data/jobs/reference/official-guide"
BASE = "https://www.ffxiv.com.tw/web/intro/guide/battle/"
JOBS = [  # slug, abbr, TC name, base class abbr
 ("paladin","PLD","騎士","GLA"),("warrior","WAR","戰士","MRD"),("darkknight","DRK","暗黑騎士",None),
 ("gunbreaker","GNB","絕槍戰士",None),("whitemage","WHM","白魔道士","CNJ"),("scholar","SCH","學者","ACN"),
 ("astrologian","AST","占星術師",None),("sage","SGE","賢者",None),("monk","MNK","武僧","PGL"),
 ("dragoon","DRG","龍騎士","LNC"),("ninja","NIN","忍者","ROG"),("samurai","SAM","武士",None),
 ("reaper","RPR","奪魂者",None),("viper","VPR","毒蛇劍士",None),("bard","BRD","吟遊詩人","ARC"),
 ("machinist","MCH","機工士",None),("dancer","DNC","舞者",None),("blackmage","BLM","黑魔道士","THM"),
 ("summoner","SMN","召喚士","ACN"),("redmage","RDM","赤魔道士",None),("pictomancer","PCT","繪靈法師",None),
 ("bluemage","BLU","青魔道士",None)]
ACQ = {"透過職業任務獲得":"class-quest","透過特職任務獲得":"job-quest","前提任務":"prerequisite-quest"}

def text_of(frag):
    frag = re.sub(r'<br\s*/?>', '\n', frag)
    frag = re.sub(r'</(p|div|li|tr|h\d)>', '\n', frag)
    frag = re.sub(r'<[^>]+>', '', frag)
    frag = html.unescape(frag).replace('\xa0', ' ')
    lines = [re.sub(r'[ \t]+', ' ', l).strip() for l in frag.split('\n')]
    return '\n'.join(l for l in lines if l)

def num(s):
    m = re.search(r'-?\d+(?:\.\d+)?', s or '')
    return float(m.group()) if m else None

def parse_table(tbl, kind):
    rows = []
    for tr in re.finditer(r'<tr id="([^"]+)">(.*?)</tr>', tbl, re.S):
        rid, body = tr.group(1), tr.group(2)
        cells = dict()
        for td in re.finditer(r'<td class="([^"]+)"[^>]*>(.*?)</td>', body, re.S):
            cells[td.group(1).split()[0]] = td.group(2)
        sk = cells.get('skill', '')
        name_html = re.search(r'<strong>(.*?)</strong>', sk, re.S)
        nh = name_html.group(1) if name_html else ''
        note = re.search(r'<span class="job_mission">([^<]*)</span>', nh)
        note_t = note.group(1).strip() if note else None
        name = text_of(re.sub(r'<span class="job_mission">.*?</span>', '', nh, flags=re.S)).replace('\n', ' ').strip()
        icon = re.search(r'<img[^>]*src="(images/icon/[^"]+)"', sk)
        jc = cells.get('jobclass', '')
        lvt = re.search(r'<p>\s*([^<]*)</p>', jc)
        learned_by = re.search(r'data-tooltip="([^"]*)"', jc)
        lv_raw = lvt.group(1).strip() if lvt else None
        r = {"id": rid, "name": name, "level": int(num(lv_raw)) if num(lv_raw) is not None else None,
             "levelRaw": lv_raw, "learnedBy": learned_by.group(1) if learned_by else None,
             "acquisition": ACQ.get(note_t, 'level') if note_t else 'level', "acquisitionNote": note_t,
             "iconRel": icon.group(1) if icon else None}
        if 'content' in cells:
            ci = re.search(r'<div class="content__info">(.*?)</div>\s*$', cells['content'].strip(), re.S) or None
            r["effect"] = text_of(ci.group(1) if ci else cells['content'])
        if kind == 'action':
            r["kind"] = text_of(cells.get('classification', ''))
            c = text_of(cells.get('cast', '')); rc = text_of(cells.get('recast', '')); mp = text_of(cells.get('cost', ''))
            r["cast"] = c; r["castSeconds"] = 0.0 if c == '即時' else num(c)
            r["recast"] = rc; r["recastSeconds"] = num(rc)
            r["mp"] = mp; r["mpValue"] = None if mp in ('-', '') else num(mp)
            dr = cells.get('distant_range', '') or cells.get('range', '')
            parts = [text_of(p) for p in re.split(r'<br\s*/?>', dr)]
            imgs = re.findall(r'src="[^"]*/(icon_[a-z_]+)\.png"', dr)
            r["rangeRaw"] = parts
            r["rangeShapeIcons"] = imgs
            r["range"] = num(parts[0]) if parts else None
            r["radius"] = num(parts[1]) if len(parts) > 1 else None
        rows.append(r)
    return rows

def parse_hud(seg):
    start = seg.find('id="anchor__hud"')
    if start < 0:
        return None
    sub = seg[start:]
    end = sub.find('job__notes__lv80caution bottom')
    sub = sub[:end] if end > 0 else sub
    sections = []
    cur = None
    token = re.compile(r'<h3 class="job__hud__title">(.*?)</h3>|<p class="([^"]*(?:job__hud__text|caption)[^"]*)">(.*?)</p>|<img[^>]*src="([^"]+)"', re.S)
    for m in token.finditer(sub):
        if m.group(1) is not None:
            cur = {"title": text_of(m.group(1)), "text": [], "highlighted": [], "images": []}; sections.append(cur)
        else:
            if cur is None:
                cur = {"title": None, "text": [], "highlighted": [], "images": []}; sections.append(cur)
            if m.group(2):
                t = text_of(m.group(3))
                cur["highlighted"] += [text_of(x) for x in re.findall(r'<span class="txt_red">(.*?)</span>', m.group(3), re.S)]
                if 'caption' in m.group(2):
                    if cur["images"]: cur["images"][-1]["caption"] = t
                    else: cur["text"].append(t)
                else:
                    cur["text"].append(t)
            elif m.group(4):
                src = m.group(4)
                if 'icon_new' in src or 'icon_update' in src: continue
                cur["images"].append({"src": src, "caption": None})
    for s in sections:
        for im in s["images"]:
            im["url"] = BASE + slug_cur + "/" + im["src"] if not im["src"].startswith('..') else None
    return sections

def parse_combo(seg):
    i = seg.find('id="anchor__pve_combo"'); j = seg.find('id="anchor__hud"')
    if i < 0: return None
    return text_of(seg[i:j if j > i else None])

def abs_url(src, slug):
    if src.startswith('http'): return src
    if src.startswith('../'): return "https://www.ffxiv.com.tw/web/intro/guide/battle/" + src[3:]
    return BASE + slug + "/" + src

def main():
    global slug_cur
    OUT.mkdir(parents=True, exist_ok=True)
    flog = json.load(open(RAW.parent / "fetch-log.json", encoding="utf8"))
    index = []
    for slug, abbr, name, basecls in JOBS:
        slug_cur = slug
        h = (RAW / f"{slug}.html").read_text(encoding="utf8")
        j = {"abbr": abbr, "slug": slug, "nameTc": name, "baseClass": basecls, "pageUrl": BASE + slug + "/",
             "fetchedAt": flog[slug]["fetched"], "rawBytes": flog[slug]["bytes"]}
        pve0 = h.find('job__content job__content--battle js__select--pve')
        pvp0 = h.find('job__content job__content--pvp')
        seg = h[pve0:pvp0] if pve0 >= 0 else h
        lu = re.search(r'job__update">Last Update:\s*<span>([^<]*)</span>', seg if pve0 >= 0 else h)
        j["lastUpdate"] = lu.group(1) if lu else None
        og = re.search(r'<p class="org_job">([^<]*)</p>', h); j["startingClassText"] = og.group(1).strip() if og else None
        rc = re.search(r'<h1 class="job__header__jobname">.*?</h1>\s*<[^>]*>\s*([^<]*)<', h, re.S)
        t = re.search(r'<title>([^<]*)</title>', h); j["title"] = t.group(1).strip() if t else None
        d = re.search(r'<meta name="description" content="([^"]*)"', h); j["description"] = html.unescape(d.group(1)) if d else None
        if pve0 < 0:
            body = h[h.find('job__header'):]
            body = re.sub(r'<script.*?</script>|<style.*?</style>', '', body, flags=re.S)
            j["pageType"] = "prose"
            j["proseText"] = text_of(body)
            j["images"] = [abs_url(s, slug) for s in re.findall(r'<img[^>]*src="([^"]+)"', body) if 'icon_new' not in s and 'icon_update' not in s]
            j["actions"] = []; j["traits"] = []; j["roleActions"] = []; j["roleTraits"] = []
        else:
            j["pageType"] = "job"
            tabs = {}
            for m in re.finditer(r'<table class="job__table ([a-z_]+)">(.*?)</table>', seg, re.S):
                tabs[m.group(1)] = m.group(2)
            j["actions"] = parse_table(tabs.get('pve_action', ''), 'action')
            j["roleActions"] = parse_table(tabs.get('job_action', ''), 'action')
            j["traits"] = parse_table(tabs.get('onlytrait', ''), 'trait')
            j["roleTraits"] = parse_table(tabs.get('rollcommontrait', ''), 'trait')
            j["extraTables"] = {k: parse_table(v, 'action') for k, v in tabs.items()
                                if k not in ('pve_action', 'job_action', 'onlytrait', 'rollcommontrait')}
            j["tablesFound"] = sorted(tabs)
            j["combo"] = parse_combo(seg)
            hud = parse_hud(seg)
            if hud:
                for s in hud:
                    for im in s["images"]:
                        im["url"] = abs_url(im["src"], slug)
            if hud:
                hud = [x for x in hud if x["title"] or x["text"] or x["images"]]
            j["hud"] = hud
            cn = re.search(r'job__notes__lv80caution">(.*?)</p>', seg, re.S)
            j["levelNote"] = text_of(cn.group(1)) if cn else None
        json.dump(j, open(OUT / f"{abbr.lower()}.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
        gated = [a for a in j["actions"] + j["roleActions"] if a["acquisition"] != 'level']
        index.append({"abbr": abbr, "slug": slug, "nameTc": name, "baseClass": basecls, "file": f"{abbr.lower()}.json",
                      "pageUrl": j["pageUrl"], "lastUpdate": j["lastUpdate"], "fetchedAt": j["fetchedAt"],
                      "actions": len(j["actions"]), "roleActions": len(j["roleActions"]), "traits": len(j["traits"]),
                      "roleTraits": len(j["roleTraits"]), "questGatedActions": len(gated),
                      "extraTables": {k: len(v) for k, v in j.get("extraTables", {}).items()}, "questGatedTraits": len([a for a in j["traits"] + j["roleTraits"] if a["acquisition"] != 'level']),
                      "hudSections": len(j.get("hud") or [])})
    json.dump({"source": "https://www.ffxiv.com.tw/web/intro/guide/battle/<slug>/", "parsedBy": "tools/job_audit/parse_official_guide.py",
               "note": "PvE content as shown at Lv100. PvP ignored. Raw HTML is local only (work/official_guide/raw).",
               "jobs": index}, open(OUT / "index.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    for r in index: print(r["abbr"], r["actions"], r["roleActions"], r["traits"], r["roleTraits"], r["questGatedActions"], r["questGatedTraits"], r["hudSections"], r["lastUpdate"])

main()
