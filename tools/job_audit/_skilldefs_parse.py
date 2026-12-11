"""Line grammar for evaluated TC Action/Trait description text.

Every line of an evaluated description is matched against anchored clause
patterns. Matched spans are removed; the residue decides whether the line was
fully consumed, partially consumed (residue kept verbatim) or unparsed.
Nothing is dropped: partial residues and unparsed lines are returned.

Confidence:
  high   - fixed template with an unambiguous label (威力, 連擊中威力, 背面攻擊威力,
           恢復力, 持續時間 attached to an explicit subject, 累積次數 ...)
  medium - value with a conditional or free-form label, or a duration whose
           subject is inferred from the preceding clause
  low    - catch-all clause (free-form effect text kept as a hint)
"""
from __future__ import annotations

import re

NUM = r"(\d+)"
PUNCT = re.compile(r"^[\s，。、：:;；（）()「」『』・/～\-]*$")
ELEMENTS = {"火": "fire", "冰": "ice", "雷": "lightning", "土": "earth", "風": "wind", "水": "water", "無": "unaspected"}


FIXED_CLAUSES = [
    (r"※該技能無法設置到快速鍵", "notHotbarAssignable"),
    (r"束縛狀態下無法發動", "cannotUseWhileBound"),
    (r"發動之後會停止自動攻擊", "stopsAutoAttack"),
    (r"受暴擊(?:或直擊)?發動率提高效果影響時，攻擊造成的傷害提高", "critRateBuffConvertsToDamage"),
    (r"該技能必定暴擊並且直擊", "guaranteedCriticalDirectHit"),
    (r"該技能必定暴擊", "guaranteedCritical"),
    (r"非戰鬥狀態下發動該技能不需要詠唱時間", "instantOutOfCombat"),
    (r"再次發動時則取消該狀態", "toggle"),
    (r"令無法戰鬥的目標以衰弱狀態重新振作起來", "raise"),
    (r"中斷目標的技能詠唱", "interrupt"),
    (r"解除目標身上部分弱化效果中的一種", "cleanse"),
    (r"目標等級高於自身等級時無效", "invalidOnHigherLevelTarget"),
    (r"命中率較低", "lowAccuracy"),
    (r"恢復自身MP", "restoresMp"),
    (r"持續恢復自身MP", "restoresMpOverTime"),
    (r"持續恢復(?:自身及周圍隊員|自身與周圍隊員|目標)的HP", "healOverTimeDescriptor"),
    (r"提高自身和周圍隊員的移動速度", "partyMovementSpeed"),
    (r"(?:指定(?:自身或)?一名(?:敵人或)?(?:隊員|敵人)為目標|以一名敵人為目標)", "targetingNote"),
    (r"自身快速移動到目標身邊", "dashToTarget"),
    (r"迅速移動到指定地點", "dashToLocation"),
    (r"攻擊之後回到原位", "returnsToOrigin"),
    (r"(?:跳起接近目標並|衝向目標並)", "gapCloser"),
    (r"每秒對範圍內的敵人造成傷害", "groundDamageOverTime"),
    (r"(?:另外，)?該能力類技能發動後，戰技與魔法也會進入冷卻時間", "triggersGlobalRecast"),
    (r"該能力類技能有單獨計算的冷卻時間，同時也會受到戰技類技能的冷卻時間的影響", "separateRecastAndGlobal"),
    (r"(?:該|此)(?:戰技|魔法|能力類技能)有單獨計算的(?:複唱|冷卻)時間(?:，[^\n]*)?", "separateRecast"),
    (r"自身對目標附加的[^\s，。]+?持續傷害效果同時只能存在一種", "exclusiveDot"),
    (r"當範圍攻擊命中複數敵人時，效果只發動\d+次", "oncePerCast"),
    (r"該效果不適用於持續傷害等狀態", "notApplicableToDot"),
    (r"治療量不會超過目標的最大HP", "healCappedAtMaxHp"),
    (r"在處於(?:星極火|靈極冰)狀態時會同時解除該狀態", "cancelsOppositeAspect"),
    (r"(?:星極火|靈極冰)狀態結束時會解除該狀態", "endsWithAspect"),
    (r"為(?:自身|目標|自身與周圍隊員|自身或一名隊員)附加能夠抵禦一定傷害的防護罩", "shieldDescriptor"),
    (r"^※.*$", "note"),
]


def _clean(s: str) -> str:
    return s.replace("　", " ").strip()


class LineParser:
    def __init__(self, status_names: set[str] | None = None, action_names: set[str] | None = None):
        self.status_names = status_names or set()
        self.action_names = action_names or set()

    # ------------------------------------------------------------------
    def parse(self, text: str) -> dict:
        items: list[dict] = []
        lines_out: list[dict] = []
        context = {"subject": None, "dot": False, "hot": False, "comboPredecessor": None, "proc": None}
        for raw_line in text.split("\n"):
            line = _clean(raw_line)
            if not line:
                continue
            spans: list[tuple[int, int]] = []
            before = len(items)
            self._parse_line(line, items, spans, context)
            residue = self._residue(line, spans)
            state = "full" if not residue else ("partial" if len(items) > before else "none")
            entry = {"text": line, "state": state}
            if residue:
                entry["residue"] = residue
            lines_out.append(entry)
        return {"items": items, "lines": lines_out}

    @staticmethod
    def _residue(line: str, spans: list[tuple[int, int]]) -> str:
        mask = [False] * len(line)
        for a, b in spans:
            for k in range(a, min(b, len(line))):
                mask[k] = True
        pieces, cur = [], []
        for ch, used in zip(line, mask):
            if used:
                if cur:
                    pieces.append("".join(cur)); cur = []
            else:
                cur.append(ch)
        if cur:
            pieces.append("".join(cur))
        rest = [p.strip() for p in pieces if not PUNCT.match(p)]
        return " | ".join(rest)

    def _add(self, items, spans, m, kind, conf, group=0, **fields):
        span = m.span(group)
        spans.append(span)
        item = {"kind": kind, "confidence": conf, "sourceSpan": m.group(group)}
        item.update({k: v for k, v in fields.items() if v is not None})
        items.append(item)
        return item

    # ------------------------------------------------------------------
    def _parse_line(self, line: str, items, spans, ctx):
        # -- attack / heal descriptor (leading clause) --------------------
        for m in re.finditer(r"(?:對|向)(?P<target>[^，。\s]*?)(?:發動|發出)(?P<rest>[^ 威，。]*?)(?P<kind>物理|魔法)攻擊", line):
            target, rest = m.group("target"), m.group("rest")
            element = next((v for k, v in ELEMENTS.items() if (k + "屬性") in rest), None)
            shape = ("line" if "直線" in rest else "cone" if "扇形" in rest else
                     "caster-circle" if "自身周圍" in target or target.startswith("周圍") else
                     "target-circle" if "周圍" in target else "single")
            hits = re.search(r"連續(\d+)次", rest)
            self._add(items, spans, m, "attack", "high", damageType="physical" if m.group("kind") == "物理" else "magic",
                      element=element, shape=shape, hits=int(hits.group(1)) if hits else None)
        for m in re.finditer(r"(?:(?<=：)|^)(?:令帶有(?P<req>[^\s]+?)狀態的)?(?:令|恢復)?(?P<who>目標|自身及周圍隊員|自身與周圍隊員|自身|範圍內自身與隊員|周圍隊員)?的?HP(?P<hot>持續)?恢復|(?:(?<=：)|^)恢復(?P<who2>目標|自身及周圍隊員|自身與周圍隊員|自身|範圍內自身與隊員|周圍隊員)的?HP", line):
            hot = bool(m.group("hot"))
            if hot:
                ctx["hot"] = True
            self._add(items, spans, m, "healDescriptor", "high", who=m.group("who") or m.group("who2"),
                      overTime=hot, requiresTargetStatus=m.group("req"))
        # -- combo ----------------------------------------------------------
        for m in re.finditer(r"連擊條件：(?P<name>[^\s]+?)(?=\s|$|連擊中)", line):
            names = [n for n in re.split(r"或", m.group("name")) if n]
            ctx["comboPredecessor"] = names
            self._add(items, spans, m, "comboPredecessor", "high", names=names)
        # -- proc prefix ----------------------------------------------------
        for m in re.finditer(r"(?P<label>追加效果|連擊成功)（發動機率(?P<p>\d+)%）：", line):
            ctx["proc"] = int(m.group("p"))
            self._add(items, spans, m, "procChance", "high", percent=int(m.group("p")), trigger=m.group("label"))
        # -- potency family -------------------------------------------------
        for m in re.finditer(r"(?P<label>[^\s：，。]*威力)：(?P<v>\d+)(?:～(?P<v2>\d+))?", line):
            label = m.group("label")
            v = int(m.group("v")); v2 = int(m.group("v2")) if m.group("v2") else None
            pos = "rear" if "背面" in label else "flank" if "側面" in label else "front" if "正面" in label else None
            combo = label.startswith("連擊中")
            if "持續傷害" in label or (label == "威力" and ctx["dot"]):
                kind, conf, cond = "dotPotency", "high", None
            elif label == "威力":
                kind, conf, cond = "potency", "high", None
            elif combo and label in ("連擊中威力", "連擊中背面攻擊威力", "連擊中側面攻擊威力"):
                kind, conf, cond = ("comboPositionalPotency" if pos else "comboPotency"), "high", None
            elif label in ("背面攻擊威力", "側面攻擊威力", "正面攻擊威力"):
                kind, conf, cond = "positionalPotency", "high", None
            elif label == "每階提升威力":
                kind, conf, cond = "perStackPotency", "high", None
            else:
                cond = re.sub(r"(攻擊)?威力$", "", label)
                kind = "conditionalPotency"
                cond_name = re.sub(r"(狀態中|效果提高中|狀態時|中|時)$", "", re.sub(r"(背面|側面)$", "", cond)).strip("「」")
                conf = "high" if cond_name in self.status_names else "medium"
                pos = pos or None
            self._add(items, spans, m, kind, conf, value=v, valueMax=v2, position=pos,
                      combo=combo or None, condition=cond, label=label,
                      comboPredecessor=ctx["comboPredecessor"] if combo else None)
        # -- heal family ----------------------------------------------------
        for m in re.finditer(r"(?P<label>[^\s：，。]*?恢復力)：(?P<v>\d+)", line):
            label = m.group("label")
            if label == "恢復力":
                kind = "hotPotency" if ctx["hot"] or "持續恢復" in line else "healPotency"
                conf, cond = "high", None
            else:
                kind, conf, cond = "conditionalHealPotency", "medium", re.sub(r"恢復力$", "", label)
            self._add(items, spans, m, kind, conf, value=int(m.group("v")), condition=cond, label=label,
                      combo=("連擊成功" in line) or None)
        # -- duration -------------------------------------------------------
        for m in re.finditer(r"(?P<label>持續時間|運轉時間|召喚時間|顯現時間)：(?:(?P<v>\d+)秒|(?P<perm>永久))", line):
            subject = ctx["subject"] or ("dot" if ctx["dot"] else "hot" if ctx["hot"] else None)
            conf = "high" if subject else "medium"
            self._add(items, spans, m, "duration", conf, seconds=int(m.group("v")) if m.group("v") else None,
                      permanent=bool(m.group("perm")) or None, subject=subject, label=m.group("label"))
        for m in re.finditer(r"最多可延長至(?P<v>\d+)秒", line):
            self._add(items, spans, m, "durationCap", "medium", seconds=int(m.group("v")), subject=ctx["subject"])
        for m in re.finditer(r"持續時間延長(?P<v>\d+)秒", line):
            self._add(items, spans, m, "durationExtension", "medium", seconds=int(m.group("v")), subject=ctx["subject"])
        # -- charges / stacks -----------------------------------------------
        for m in re.finditer(r"累積次數：(?P<v>\d+)", line):
            self._add(items, spans, m, "charges", "high", value=int(m.group("v")))
        for m in re.finditer(r"最大階數：(?P<v>\d+)階", line):
            self._add(items, spans, m, "maxStacks", "high" if ctx["subject"] else "medium", value=int(m.group("v")), subject=ctx["subject"])
        for m in re.finditer(r"最多可以累積(?P<v>\d+)階", line):
            self._add(items, spans, m, "maxStacks", "medium", value=int(m.group("v")), subject=ctx["subject"])
        # -- area falloff ---------------------------------------------------
        for m in re.finditer(r"攻擊複數敵人時，對(?P<who>目標|第一個)之外的敵人威力降低(?P<p>\d+)%", line):
            self._add(items, spans, m, "secondaryTargetFalloff", "high", percent=int(m.group("p")))
        # -- resources ------------------------------------------------------
        for m in re.finditer(r"獲得(?P<n>\d+)點(?P<res>[^\s，。與]+?)(?:與(?P<n2>\d+)點(?P<res2>[^\s，。]+))?(?=\s|$|，|。)", line):
            self._add(items, spans, m, "gaugeGain", "high", amount=int(m.group("n")), resource=m.group("res"),
                      combo=("連擊成功" in line) or None)
            if m.group("res2"):
                items.append({"kind": "gaugeGain", "confidence": "high", "sourceSpan": m.group(0),
                              "amount": int(m.group("n2")), "resource": m.group("res2")})
        for m in re.finditer(r"獲得(?P<res>[^\s，。\d]+?)與(?P<n>\d+)點(?P<res2>[^\s，。]+)", line):
            self._add(items, spans, m, "gaugeGain", "medium", amount=int(m.group("n")), resource=m.group("res2"), also=m.group("res"))
        for m in re.finditer(r"消耗(?P<n>\d+)(?P<unit>點|階)(?P<res>[^\s，。]+)", line):
            self._add(items, spans, m, "gaugeSpend", "high", amount=int(m.group("n")), unit=m.group("unit"), resource=m.group("res"))
        for m in re.finditer(r"(?:發動時)?會?消耗全部的(?P<res>[^\s，。將]+)", line):
            self._add(items, spans, m, "gaugeSpend", "high", amount="all", resource=m.group("res"))
        for m in re.finditer(r"持續消耗(?P<res>[^\s，。\d]+?)(?P<n>\d+)點", line):
            self._add(items, spans, m, "gaugeDrain", "medium", amount=int(m.group("n")), resource=m.group("res"))
        for m in re.finditer(r"(?P<res>[^\s：，。]+?)消耗量越高威力越大", line):
            self._add(items, spans, m, "potencyScalesWith", "medium", resource=m.group("res"))
        # -- requirement ----------------------------------------------------
        for m in re.finditer(r"發動條件：(?P<t>.+)$", line):
            req = self._requirement(m.group("t"))
            self._add(items, spans, m, "requirement", req.pop("confidence"), text=m.group("t"), **req)
        # -- granted effects / statuses ------------------------------------
        for m in re.finditer(r"(?P<label>追加效果|連擊成功)(?:（[^）]*）)?：(?P<t>[^\s]+)", line):
            t = m.group("t")
            if any(t.startswith(p) for p in ("獲得", "恢復", "消耗")):
                spans.append((m.start(), m.start("t")))
                continue
            if re.search(r"威力|恢復力", t):
                spans.append((m.start(), m.start("t")))
                continue
            stacks = re.match(r"(?P<n>\d+)階(?P<name>.+)$", t)
            name = stacks.group("name") if stacks else t
            name = re.sub(r"^為(?:自身|目標)附加(?:\d+階)?", "", name)
            name = re.sub(r"狀態$", "", name)
            if "持續傷害" in name:
                ctx["dot"] = True
            known = name in self.status_names
            ctx["subject"] = name
            self._add(items, spans, m, "grantsEffect", "high" if known else "medium",
                      name=name, stacks=int(stacks.group("n")) if stacks else None, knownStatusName=known,
                      chancePercent=ctx["proc"], trigger=m.group("label"))
        for m in re.finditer(r"(?:為|對)(?P<who>自身|目標|自身與周圍隊員|自身或一名隊員)附加(?:(?P<n>\d+)階的?)?(?P<name>[^\s，。]+?)狀態", line):
            name = m.group("name")
            ctx["subject"] = name
            if "持續傷害" in name:
                ctx["dot"] = True
            self._add(items, spans, m, "grantsEffect", "high" if name in self.status_names else "medium",
                      name=name, stacks=int(m.group("n")) if m.group("n") else None, target=m.group("who"),
                      knownStatusName=name in self.status_names)
        if re.match(r"^(?:連擊成功|追加效果)：持續傷害$", line) or line.endswith("持續傷害"):
            ctx["dot"] = True
        for m in re.finditer(r"(?P<name>[^\s：，。]+?)效果：(?P<t>.+)$", line):
            name = m.group("name")
            if name in ("追加", "連擊成功"):
                continue
            ctx["subject"] = name
            self._add(items, spans, m, "effectText", "low", subject=name, text=m.group("t"),
                      knownStatusName=name in self.status_names)
        # -- recast notes ---------------------------------------------------
        for m in re.finditer(r"與(?P<name>[^\s，。]+?)共用(?:複唱|冷卻)時間", line):
            self._add(items, spans, m, "sharedRecast", "high", withName=m.group("name"))
        for m in re.finditer(r"此能力類技能發動(?:時會受到公共冷卻時間的影響|後會產生公共冷卻時間)", line):
            self._add(items, spans, m, "globalRecastInteraction", "high", text=m.group(0))
        # -- replacement ----------------------------------------------------
        for m in re.finditer(r"(?P<a>[^\s，。、]+?)變為(?P<b>[^\s，。、]+)", line):
            self._add(items, spans, m, "replacementText", "medium", fromName=m.group("a"), toName=m.group("b"))
        # -- mitigation / misc numeric hints --------------------------------
        for m in re.finditer(r"(?P<t>[^\s，。]*?(?:傷害減輕|受到的傷害減輕|所受的傷害減輕|所受到的傷害減輕|造成的傷害提高|HP恢復效果提高|縮短))(?P<p>\d+)%", line):
            self._add(items, spans, m, "percentEffect", "medium", text=m.group("t"), percent=int(m.group("p")), subject=ctx["subject"])
        for m in re.finditer(r"恢復(?:自身)?最大(?P<what>HP|MP)的(?P<p>\d+)%", line):
            self._add(items, spans, m, "percentRestore", "medium", resource=m.group("what"), percent=int(m.group("p")))
        for m in re.finditer(r"迅速移動到(?:自身)?(?P<dir>前方|後方)?(?P<n>\d+)米處|後跳(?P<b>\d+)米距離", line):
            self._add(items, spans, m, "movement", "medium", meters=int(m.group("n") or m.group("b")), direction=m.group("dir") or ("back" if m.group("b") else None))
        for m in re.finditer(r"(?P<n>\d+)/(?P<m>\d+)/(?P<o>\d+)", line):
            self._add(items, spans, m, "tieredValues", "low", values=[int(m.group("n")), int(m.group("m")), int(m.group("o"))])
        # -- shields ----------------------------------------------------------
        for m in re.finditer(r"該防護罩能夠抵消相當於(?:(?P<pct>治療量|目標最大HP|自身最大HP)(?P<p>\d+)%|(?P<n1>\d+)恢復力|恢復力(?P<n2>\d+))的傷害量?", line):
            if m.group("p"):
                self._add(items, spans, m, "shield", "high", basis=m.group("pct"), percent=int(m.group("p")), subject=ctx["subject"])
            else:
                self._add(items, spans, m, "shield", "high", basis="potency", value=int(m.group("n1") or m.group("n2")), subject=ctx["subject"])
        for m in re.finditer(r"(?P<n>\d+)階時：抵消相當於目標最大HP(?P<p>\d+)%的傷害量", line):
            self._add(items, spans, m, "shield", "medium", basis="目標最大HP", percent=int(m.group("p")), condition=f"{m.group('n')}階")
        # -- step / tier conditional values ----------------------------------
        for m in re.finditer(r"成功(?P<n>\d+)次時：威力(?P<v>\d+)(?:且效果量為(?P<p>\d+)%)?", line):
            self._add(items, spans, m, "conditionalPotency", "high", value=int(m.group("v")), condition=f"成功{m.group('n')}次",
                      effectPercent=int(m.group("p")) if m.group("p") else None)
        for m in re.finditer(r"(?P<n>\d+)種(?P<what>[^\s：]+?)時：(?P<p>\d+)%", line):
            self._add(items, spans, m, "tieredPercent", "medium", condition=f"{m.group('n')}種{m.group('what')}", percent=int(m.group("p")))
        for m in re.finditer(r"效果量：(?P<v>\d+)", line):
            self._add(items, spans, m, "effectAmount", "medium", value=int(m.group("v")), subject=ctx["subject"])
        for m in re.finditer(r"自身處於非戰鬥狀態時直接獲得(?P<n>\d+)階(?P<res>[^\s，。]+)", line):
            self._add(items, spans, m, "gaugeGain", "high", amount=int(m.group("n")), resource=m.group("res"), outOfCombat=True)
        for m in re.finditer(r"(?:令|使)(?P<who>目標及其周圍的敵人|目標|自身周圍的敵人)陷入(?:(?P<p>\d+)%)?(?P<name>[^\s，。]+?)狀態", line):
            self._add(items, spans, m, "grantsEffect", "high" if m.group("name") in self.status_names else "medium",
                      name=m.group("name"), target=m.group("who"), percent=int(m.group("p")) if m.group("p") else None,
                      knownStatusName=m.group("name") in self.status_names)
        for m in re.finditer(r"無法與(?P<name>[^\s，。]+?)(?:效果)?共存", line):
            self._add(items, spans, m, "exclusiveWith", "high", name=m.group("name"))
        for m in re.finditer(r"(?P<cause>發動[^\s，。]*?技能|發動戰技|發動其他召喚技能)會導致該效果消失", line):
            self._add(items, spans, m, "effectEndsOn", "high", cause=m.group("cause"), subject=ctx["subject"])
        # -- fixed qualitative clauses -----------------------------------------
        for pattern, kind in FIXED_CLAUSES:
            for m in re.finditer(pattern, line):
                self._add(items, spans, m, kind, "high")
        # condition prefixes that introduce a clause parsed above
        for m in re.finditer(r"(?:滿足發動條件後，|一定時間內，|同時，|另外，|發動後，|該技能命中後，|若自身已(?:經)?附加(?P<name>[^\s，。]+?)狀態，則|"
                             r"發動時，若[^，]+，且[^，]+，則會|發動時，若[^，]+，則會|平衡量譜中[^，]+時，|指定一名隊員(?:為目標)?，|"
                             r"發動(?:星極抽卡或靈極抽卡)後，|自身處於[^，]+狀態時(?:效果變為)?)", line):
            spans.append(m.span())
            if m.group("name"):
                items.append({"kind": "conditionPrefix", "confidence": "medium", "sourceSpan": m.group(0), "status": m.group("name")})

    # ------------------------------------------------------------------
    def _requirement(self, t: str) -> dict:
        out: dict = {"confidence": "medium"}
        parts = re.split(r"且|，", t)
        parsed = []
        for p in parts:
            p = p.strip()
            m = re.match(r"^(?P<res>[^\d]+?)(?P<n>\d+)(?P<unit>點|階)(?P<cmp>以上)?$", p)
            if m:
                parsed.append({"type": "resourceAtLeast", "resource": m.group("res").replace("自身處於戰鬥狀態", ""),
                               "amount": int(m.group("n")), "unit": m.group("unit")})
                continue
            m = re.match(r"^(?P<res>[^\d]+?)不足(?P<n>\d+)(?P<unit>點|階)$", p)
            if m:
                parsed.append({"type": "resourceBelow", "resource": m.group("res"), "amount": int(m.group("n")), "unit": m.group("unit")})
                continue
            m = re.match(r"^(?P<neg>非)?(?P<st>.+?)狀態中$", p)
            if m:
                parsed.append({"type": "statusAbsent" if m.group("neg") else "statusPresent", "status": m.group("st")})
                continue
            if p in ("自身處於戰鬥狀態", "自身處於戰鬥狀態中"):
                parsed.append({"type": "inCombat"})
                continue
            if p in self.status_names:
                parsed.append({"type": "statusPresent", "status": p})
                continue
            parsed.append({"type": "text", "text": p})
        out["conditions"] = parsed
        if all(c["type"] != "text" for c in parsed):
            out["confidence"] = "high"
        return out
