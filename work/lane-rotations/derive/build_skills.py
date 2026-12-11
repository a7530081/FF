"""Part 1: structured skill model from the TC 7.3 text + sheet columns.

Reads data/jobs/generated/<job>/{actions,traits,statuses}.json (already parsed by
tools/job_audit/build_skill_defs.py from ActionTransient/TraitTransient/Status + Action columns)
and normalises it into one effect model per action per level bracket.  Extra regexes here close
gaps the generic parser left (trait multipliers, recast/cast changes, stack caps, durations,
'grants X' states).  Every fragment that is still not understood is kept verbatim under
`unparsed`, never guessed.

Run: python -B work/lane-rotations/derive/build_skills.py
Out: work/lane-rotations/derive/skills.json, parse-coverage.json
"""
import json, re, glob, os, collections

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
GEN = os.path.join(ROOT, "data", "jobs", "generated")
OUT = os.path.dirname(os.path.abspath(__file__))

# ---- extra text rules (T1: these read the TC wording) -------------------------------------------
RX = [
    ("traitDamageMultiplier", re.compile(r"技能造成的傷害提高至基本值的([0-9.]+)倍"), lambda m: {"multiplier": float(m.group(1))}),
    ("traitHealMultiplier", re.compile(r"恢復量也提高至基本值的([0-9.]+)倍"), lambda m: {"multiplier": float(m.group(1))}),
    ("recastSetTo", re.compile(r"(\S+?)的冷卻時間縮短到([0-9.]+)秒"), lambda m: {"action": m.group(1), "seconds": float(m.group(2))}),
    ("durationSetTo", re.compile(r"(\S+?)的持續時間延長到([0-9.]+)秒"), lambda m: {"action": m.group(1), "seconds": float(m.group(2))}),
    ("effectAmountSetTo", re.compile(r"(\S+?)的效果量提高到([0-9.]+)%"), lambda m: {"status": m.group(1), "percent": float(m.group(2))}),
    ("stackCapSetTo", re.compile(r"(\S+?)(?:可以累積到|的累積次數增加到|最多可以累積)([0-9]+)(?:階|次)"), lambda m: {"subject": m.group(1), "max": int(m.group(2))}),
    ("instantCast", re.compile(r"發動(\S+?)不需要詠唱時間"), lambda m: {"action": m.group(1)}),
    ("chargesSetTo", re.compile(r"(\S+?)的(?:最大)?累積(?:次數|使用次數)(?:增加|提高)?(?:到|至)([0-9]+)"), lambda m: {"action": m.group(1), "charges": int(m.group(2))}),
    ("potencyUp", re.compile(r"(\S+?)的威力提高(?:到|至)?([0-9]+)"), lambda m: {"action": m.group(1), "value": int(m.group(2))}),
    ("damageUpPercent", re.compile(r"(?:自身)?(?:發動)?(\S*?)(?:攻擊)?造成的傷害提高([0-9]+)%"), lambda m: {"scope": m.group(1), "percent": int(m.group(2))}),
    ("damageTakenUpPercent", re.compile(r"(?:目標)?(?:受到|所受)(?:的)?(\S*?)傷害提高([0-9]+)%"), lambda m: {"scope": m.group(1), "percent": int(m.group(2))}),
    ("damageTakenDownPercent", re.compile(r"(?:受到|所受)(?:的)?(\S*?)傷害(?:減輕|降低)([0-9]+)%"), lambda m: {"scope": m.group(1), "percent": int(m.group(2))}),
    ("hasteRecastCast", re.compile(r"(?:詠唱時間和複唱時間|詠唱時間與複唱時間|複唱時間和詠唱時間|戰技與魔法的詠唱時間和複唱時間|自動攻擊間隔、戰技與魔法的詠唱時間和複唱時間)縮短([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("critRateUp", re.compile(r"暴擊發動率提高([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("dhRateUp", re.compile(r"直擊發動率提高([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("gainsStatus", re.compile(r"(?:可獲得|獲得|附加)([^\s，、。：]+?(?:預備|雲砧|火苗))"), lambda m: {"status": m.group(1)}),
    ("mpRestorePoints", re.compile(r"恢復([0-9]+)點MP"), lambda m: {"mp": int(m.group(1))}),
    ("aspectPotencyPercent", re.compile(r"(火|冰)屬性魔法威力(提高|降低)([0-9]+)%"), lambda m: {"element": m.group(1), "sign": 1 if m.group(2) == "提高" else -1, "percent": int(m.group(3))}),
    ("targetOutgoingDown", re.compile(r"令目標物理攻擊造成的傷害降低([0-9]+)%，魔法攻擊造成的傷害降低([0-9]+)%"), lambda m: {"physical": int(m.group(1)), "magic": int(m.group(2))}),
    ("enemiesOutgoingDown", re.compile(r"(?:使)?自身周圍的敵人攻擊傷害降低([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("nextSpellInstant", re.compile(r"下次詠唱的魔法沒有任何詠唱時間"), lambda m: {}),
    ("ignorePositionalRequirement", re.compile(r"無視技能的方向要求"), lambda m: {}),
    ("knockbackImmunity", re.compile(r"擊退與吸引效果失效"), lambda m: {}),
    ("castNotInterrupted", re.compile(r"詠唱的魔法不會被任何妨礙打斷"), lambda m: {}),
    ("partyPercentHeal", re.compile(r"恢復自身及周圍隊員最大HP的([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("lifesteal", re.compile(r"將自身物理攻擊所造成傷害的一部分轉化為自身的HP"), lambda m: {}),
    ("enmityUp", re.compile(r"(?:極大幅度增加戰鬥時獲得的仇恨量|令目標對自身仇恨提高|繼續提高自身仇恨)"), lambda m: {}),
    ("enmityTransfer", re.compile(r"將自身仇恨的([0-9]+)%轉移給目標隊員"), lambda m: {"percent": int(m.group(1))}),
    ("thunderheadOnAspectChange", re.compile(r"未處於星極火或靈極冰狀態時附加其中任意一種狀態，以及星極火與靈極冰狀態相互轉換時(?:可獲得雲砧)?"), lambda m: {"grants": "雲砧"}),
    ("summonsDemi", re.compile(r"召喚化身"), lambda m: {}),
    ("conditionalPotencyUp", re.compile(r"(\S+?)狀態下威力提升([0-9]+)"), lambda m: {"status": m.group(1), "value": int(m.group(2))}),
    ("partyDamageUpPercent", re.compile(r"令自身及周圍[0-9]*米?內?的隊員攻擊傷害提高([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("aspectMpCost", re.compile(r"(火|冰)屬性魔法消耗的MP(提高2倍|變為0)"), lambda m: {"element": m.group(1), "rule": m.group(2)}),

    # ---- v2 additions (only new kinds; appended so older kinds keep their order) ----
    ("potencyTableEntry", re.compile(r"(\S+?)的威力：([0-9]+)"), lambda m: {"action": m.group(1), "value": int(m.group(2))}),
    ("healPotencyTo", re.compile(r"(\S+?)的恢復力(?:提高)?(?:到|至)([0-9]+)"), lambda m: {"action": m.group(1), "value": int(m.group(2))}),
    ("potencyRaisedTo", re.compile(r"(?:下一次發動的(\S+?))?(?<!的)威力(?:提高|提升)(?:到|至)([0-9]+)"), lambda m: {"action": m.group(1), "value": int(m.group(2))}),
    ("potencyUpBare", re.compile(r"^(\S+?)威力提高([0-9]+)(?![0-9%])", re.M), lambda m: {"action": m.group(1), "value": int(m.group(2))}),
    ("potencyBoostOn", re.compile(r"發動(\S+?)時威力提升([0-9]+)(?![0-9%])"), lambda m: {"action": m.group(1), "value": int(m.group(2))}),
    ("potencyBoostFlat", re.compile(r"(?<![時下])威力提升([0-9]+)(?![0-9%])"), lambda m: {"value": int(m.group(1))}),
    ("potencyBoostPercent", re.compile(r"(?:發動的1次魔法|發動的魔法)?威力提升([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("potencyPerHitRaisedTo", re.compile(r"(\S+?)的「每命中1次戰技的威力」提高到([0-9]+)"), lambda m: {"action": m.group(1), "value": int(m.group(2))}),
    ("recastReducedBy", re.compile(r"(?:[^\s，、。]*，)?(\S+?)的冷卻時間縮短([0-9.]+)秒"), lambda m: {"action": m.group(1), "seconds": float(m.group(2))}),
    ("recastReducedBy", re.compile(r"(\S+?)的冷卻時間縮短到1秒"), lambda m: {"action": m.group(1), "setTo": 1.0}),
    ("castReducedBy", re.compile(r"魔法詠唱時間縮短([0-9.]+)秒"), lambda m: {"seconds": float(m.group(1))}),
    ("castTimeSetTo", re.compile(r"(\S+?)的詠唱時間縮短到([0-9.]+)秒"), lambda m: {"action": m.group(1), "seconds": float(m.group(2))}),
    ("castTimeHalved", re.compile(r"(火|冰)屬性魔法詠唱時間減半"), lambda m: {"element": m.group(1)}),
    ("cooldownReset", re.compile(r"重置(?:[0-9]+次)?(\S+?)的冷卻時間"), lambda m: {"action": m.group(1)}),
    ("sharedCooldown", re.compile(r"與(\S+?)共享冷卻時間"), lambda m: {"with": m.group(1)}),
    ("stackMaxIncrease", re.compile(r"(\S+?)?的?最大階數(?:增加至|增加到|提高到)([0-9]+)階?"), lambda m: {"subject": m.group(1), "max": int(m.group(2))}),
    ("stackMax", re.compile(r"最大階數：([0-9]+)"), lambda m: {"max": int(m.group(1))}),
    ("stackMax", re.compile(r"最多(?:可)?累積(?:到)?([0-9]+)階"), lambda m: {"max": int(m.group(1))}),
    ("chargesMax", re.compile(r"(\S+?)?(?:的)?(?:累積次數增加到|最多可累積)([0-9]+)次"), lambda m: {"subject": m.group(1), "max": int(m.group(2))}),
    ("stackRefresh", re.compile(r"階數刷新為([0-9]+)階"), lambda m: {"stacks": int(m.group(1))}),
    ("appliesStacks", re.compile(r"(?:對自身|為自身|同時)?附加([0-9]+)階([^\s，、。：狀後]+?)(?:狀態)?(?=[，、。\s]|$)"), lambda m: {"status": m.group(2), "stacks": int(m.group(1))}),
    ("appliesStacks", re.compile(r"(?:發動\S*可)?獲得([0-9]+)階([^\s，、。：狀]+?)(?:狀態)?(?=[，、。\s]|$)"), lambda m: {"status": m.group(2), "stacks": int(m.group(1))}),
    ("periodicStack", re.compile(r"每(?:隔)?([0-9]+)秒獲得(?:1階|一階)([^\s，、。：]+?)(?:狀態)?(?:，最多可累積([0-9]+)階)?(?=[，、。\s]|$)"), lambda m: {"seconds": int(m.group(1)), "status": m.group(2), "max": int(m.group(3)) if m.group(3) else None}),
    ("appliesStatus", re.compile(r"(?:對自身|為自身|為自身及周圍[0-9]+米以內的隊員)附加([^\s，、。：階]+?)狀態"), lambda m: {"status": m.group(1)}),
    ("gaugeGrantedOn", re.compile(r"(?:發動時)?獲得([0-9]+)點([^\s，、。：]+?量值)"), lambda m: {"resource": m.group(2), "amount": int(m.group(1))}),
    ("gaugeGrantedOn", re.compile(r"可獲得([^\s，、。：]+?量值)"), lambda m: {"resource": m.group(1), "amount": None}),
    ("gaugeGainSetTo", re.compile(r"(\S+?增加量)提高到([0-9]+)"), lambda m: {"resource": m.group(1), "amount": int(m.group(2))}),
    ("gaugeConversion", re.compile(r"每一道閃可轉換([0-9]+)點(\S+?)(?=[，、。\s]|$)"), lambda m: {"resource": m.group(2), "amount": int(m.group(1))}),
    ("healingCastUpPercent", re.compile(r"(?:周圍隊員|自身)?發動治療魔法的治療量提高([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("healingCastMultiplier", re.compile(r"發動1次治療魔法的治療量提高([0-9.]+)倍"), lambda m: {"multiplier": float(m.group(1))}),
    ("healingTakenUpPercent", re.compile(r"所受的HP恢復效果提高([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("maxHpUpPercent", re.compile(r"最大HP提高([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("shieldPercentOfMaxHp", re.compile(r"抵消相當於(?:自身)?最大HP([0-9]+)%的傷害"), lambda m: {"percent": int(m.group(1))}),
    ("shieldPercentOfHeal", re.compile(r"(?:(\S+?)的?效果量：)?抵消相當於(?:治療量|恢復量)([0-9]+)%的傷害"), lambda m: {"subject": m.group(1), "percent": int(m.group(2))}),
    ("shieldPerCleanse", re.compile(r"每解除一個狀態，防護罩的效果量上升([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("shieldBreakEffect", re.compile(r"(?:附加自身的)?防護罩因吸收到足夠的傷害而消失時，(\S+?)的冷卻時間縮短([0-9]+)秒"), lambda m: {"action": m.group(1), "seconds": int(m.group(2))}),
    ("damageTakenDownArea", re.compile(r"(?:隊員)?所受到的傷害會減輕([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("targetOutgoingDownSingle", re.compile(r"目標攻擊造成的傷害降低([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("targetCritTakenUp", re.compile(r"目標被暴擊率提高([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("guaranteedCrit", re.compile(r"必定(?:打出)?暴擊(並且直擊)?"), lambda m: {"alsoDirectHit": bool(m.group(1))}),
    ("nextCastsInstant", re.compile(r"前([0-9]+)次詠唱的魔法沒有任何詠唱時間"), lambda m: {"count": int(m.group(1))}),
    ("mpCostFree", re.compile(r"(?:可以)?不(?:會)?消耗MP"), lambda m: {}),
    ("mpCostReducedPercent", re.compile(r"(?:全部魔法的MP消耗減少|消耗的MP降低|MP消耗減少)([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("mpCostMultiplier", re.compile(r"將MP消耗降為(2/3)"), lambda m: {"multiplier": round(2 / 3, 4)}),
    ("mpRestoreAll", re.compile(r"恢復自身全部MP"), lambda m: {}),
    ("partyHealFull", re.compile(r"恢復自身及周圍隊員全部HP"), lambda m: {}),
    ("lifestealPercent", re.compile(r"恢復傷害量([0-9]+)%的HP"), lambda m: {"percent": int(m.group(1))}),
    ("currentHpPercentDamage", re.compile(r"等同其當前HP([0-9%或]+)的傷害"), lambda m: {"percents": [int(x) for x in re.findall(r"[0-9]+", m.group(1))]}),
    ("fixedDamage", re.compile(r"固定傷害：([0-9]+)"), lambda m: {"value": int(m.group(1))}),
    ("hpCostPercent", re.compile(r"(?:發動時消耗|HP降至最大HP的)([0-9]+)%(?:的最大HP)?"), lambda m: {"percent": int(m.group(1))}),
    ("invulnerableExceptSpecial", re.compile(r"免除自身受到的任何傷害"), lambda m: {}),
    ("hpFloorOne", re.compile(r"均無法令HP減少到1以下"), lambda m: {}),
    ("moveSpeedUpPercent", re.compile(r"移動速度(?:提高|提升)([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("moveSpeedDownPercent", re.compile(r"移動速度會?降低([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("evadeRateUp", re.compile(r"迴避率提高([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("parryRateUp", re.compile(r"招架發動率提高([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("knockbackDistance", re.compile(r"擊退([0-9]+)米"), lambda m: {"meters": int(m.group(1))}),
    ("selfSlowOnHit", re.compile(r"使攻擊者減速([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("inflictsMagicDamageUp", re.compile(r"自身造成的魔法傷害提高([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("armorOnlyPartyBuff", re.compile(r"以(近身|遠程)攻擊為主的職業提高([0-9]+)%，其他職業提高([0-9]+)%"), lambda m: {"focus": m.group(1), "focusPercent": int(m.group(2)), "otherPercent": int(m.group(3))}),
    ("hitCountPerCast", re.compile(r"發動(\S+?)時造成([0-9]+)次傷害"), lambda m: {"action": m.group(1), "hits": int(m.group(2))}),
    ("comboSkipRequirement", re.compile(r"戰技無需連擊條件即可連擊成功"), lambda m: {}),
    ("breaksCombo", re.compile(r"此技能會中斷連擊"), lambda m: {}),
    ("noEnmityDrop", re.compile(r"令攻擊造成的傷害降低([0-9]+)%為代價提升自身仇恨"), lambda m: {"damageDownPercent": int(m.group(1))}),
    ("traitDamageMultiplierBase", re.compile(r"技能造成的傷害提高至基本傷害的([0-9.]+)倍"), lambda m: {"multiplier": float(m.group(1)), "note": "same meaning as traitDamageMultiplier, 基本傷害 wording"}),
    ("traitPetDamageMultiplier", re.compile(r"設置的(\S+?)造成的傷害也提高至基本傷害的([0-9.]+)倍"), lambda m: {"pet": m.group(1), "multiplier": float(m.group(2))}),
    ("healFormula", re.compile(r"治療量：恢復力([0-9]+)＋累積所受傷害的([0-9]+)%"), lambda m: {"basePotency": int(m.group(1)), "damageTakenPercent": int(m.group(2))}),
    ("separateCooldown", re.compile(r"(?:該戰技|該能力|該魔法|該技能)(?:不僅)?有單獨計算的冷卻時間"), lambda m: {}),
    ("followUpUses", re.compile(r"可以發動([0-9]+)次變化後的技能"), lambda m: {"count": int(m.group(1))}),
    ("provoke", re.compile(r"向目標進行挑釁"), lambda m: {}),
    ("pullAlly", re.compile(r"將目標隊員吸引到自己身邊"), lambda m: {}),
    ("procWhenGaugeHigher", re.compile(r"發動時(白魔元|黑魔元)高於(白魔元|黑魔元)則([0-9]+)%發動追加效果"), lambda m: {"higher": m.group(1), "lower": m.group(2), "percent": int(m.group(3))}),
    ("nextCastNoCastTime", re.compile(r"下次詠唱(?:的)?([^，不]+?)(?:時)?不需要詠唱時間"), lambda m: {"action": m.group(1)}),
    ("nextCastNoMp", re.compile(r"下次詠唱(?:的)?([^，不]+?)(?:時不需要詠唱時間也)?(?:時)?不(?:會)?消耗MP"), lambda m: {"action": m.group(1)}),
    ("noMpRegen", re.compile(r"MP不會自然恢復"), lambda m: {}),
    ("recastTimeSetTo", re.compile(r"(\S+?)的複唱時間縮短到([0-9.]+)秒"), lambda m: {"action": m.group(1), "seconds": float(m.group(2))}),
    ("procRateSetTo", re.compile(r"的機率上升到([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("procRate", re.compile(r"發動機率([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("fullHealTarget", re.compile(r"令(?:目標|一名隊員的)HP(?:與(MP))?完全恢復"), lambda m: {"alsoMp": bool(m.group(1))}),
    ("recastSelfSetTo", re.compile(r"(?<!的)冷卻時間縮短到([0-9.]+)秒"), lambda m: {"seconds": float(m.group(1))}),
    ("potencyUpWhenTargetStatus", re.compile(r"目標處於(\S+?)狀態時威力提高"), lambda m: {"status": m.group(1), "value": None}),
    ("hpThresholdPotency", re.compile(r"HP在([0-9]+)%以下時：([0-9]+)"), lambda m: {"belowPercent": int(m.group(1)), "potency": int(m.group(2))}),
    ("potencyUpPercentFor", re.compile(r"發動的(\S+?)威力提高([0-9]+)%"), lambda m: {"scope": m.group(1), "percent": int(m.group(2))}),
    ("areaDebuffPackage", re.compile(r"傷害降低([0-9]+)%、加重([0-9]+)%、減速([0-9]+)%"), lambda m: {"damageDown": int(m.group(1)), "vulnerability": int(m.group(2)), "slow": int(m.group(3))}),
    ("stackValueTable", re.compile(r"(\S+?)([0-9])階時：([0-9]+)%"), lambda m: {"status": m.group(1), "stacks": int(m.group(2)), "percent": int(m.group(3))}),
    ("gaugeThreshold", re.compile(r"(伶俐|[^\s，、：]+?)([0-9]+)點以上時"), lambda m: {"resource": m.group(1), "value": int(m.group(2))}),
]

# whole-text rules (evaluated on the bracket text, not the residue)
RX_TEXT = [
    ("stepResultTable", re.compile(r"成功([0-9])次時：威力([0-9]+)(?:且效果量為([0-9]+)%)?"), lambda m: {"successes": int(m.group(1)), "potency": int(m.group(2)), "effectPercent": int(m.group(3)) if m.group(3) else None}),
]

# connective/qualifier fragments that carry no numbers or states of their own once the sentence
# they belong to has been read; they are dropped from `unparsed` (counted in parse-coverage.json).
CONNECTIVE = re.compile(r"^(?:還會|自身的|不過|但|射擊目標，同時|發動此效果時會|發動\S{1,12}時，?|同時|並且|此外|效果|發動時|發動後|持續時間內|效果時間內|一定時間內|該技能|該戰技|該能力|該魔法|」的效果|的效果|"
                        r"(?:一定時間內)?令?(?:自身受到的)?除特定攻擊之外其他所有|除自動攻擊外的，?(?:恢復技能的)?|自身與召喚獸除自動攻擊外的，恢復技能的|"
                        r"部分技能的(?:威力|恢復力)提高|該技能的威力與.+效果量隨舞步技能的成功次數而有所不同)$")
QUOTES = re.compile(r"[「」『』]")


def extra(text):
    out = []
    for kind, rx, f in RX:
        for m in rx.finditer(text or ""):
            d = {"kind": kind, "sourceSpan": m.group(0), "provenance": "T1-regex(derive)"}
            d.update(f(m))
            out.append(d)
    return out


CONN_DROPPED = collections.Counter()


def extra_text(text, have):
    """whole-text rules; only for brackets that had unparsed fragments (keeps older output untouched)."""
    out = []
    for kind, rx, f in RX_TEXT:
        for m in rx.finditer(text):
            d = {"kind": kind, "sourceSpan": m.group(0), "provenance": "T1-regex(derive)"}
            d.update(f(m))
            out.append(d)
    return out


def residue_left(residues, ex):
    still = []
    spans = [x["sourceSpan"] for x in ex]
    for u in residues:
        r = u
        for sp in spans:
            r2 = r.replace(sp, "")
            if r2 == r:  # parser stripped quotes from residues but spans keep them
                r2 = QUOTES.sub("", r).replace(QUOTES.sub("", sp), "")
            if r2 == r and re.search(r"[，。]", sp):  # span greedily started in an earlier clause
                tail = re.split(r"[，。]", QUOTES.sub("", sp))[-1]
                if len(tail) >= 4:
                    r2 = QUOTES.sub("", r).replace(tail, "")
            r = r2
        r = r.strip(" ，、。/|")
        if len(r) < 2:
            continue
        if CONNECTIVE.match(r):
            CONN_DROPPED[r] += 1
            continue
        still.append(r)
    return still


def atomic_dump(obj, path, indent):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)
    os.replace(tmp, path)


def norm_bracket(b, sheet):
    items = b.get("items", [])
    e = {"from": b["fromLevel"], "to": b["toLevel"], "text": b["text"]}
    pot = None; combo = []; pos = []; cond = []; heal = None; hot = None; dot = None; falloff = None
    durs = []; grants = []; reqs = []; gg = []; gs = []; procs = []; pct = []; shields = []; charges = None; misc = []
    for it in items:
        k = it["kind"]
        if k == "potency" and pot is None: pot = it["value"]
        elif k == "comboPotency": combo.append({"value": it["value"], "after": it.get("comboPredecessor")})
        elif k in ("positionalPotency", "comboPositionalPotency"): pos.append({"value": it["value"], "position": it.get("position"), "combo": k.startswith("combo"), "after": it.get("comboPredecessor")})
        elif k == "conditionalPotency": cond.append({"value": it["value"], "condition": it.get("condition")})
        elif k == "perStackPotency": cond.append({"perStack": it["value"]})
        elif k == "healPotency" and heal is None: heal = it["value"]
        elif k == "conditionalHealPotency": cond.append({"heal": it["value"], "condition": it.get("condition")})
        elif k == "hotPotency": hot = it["value"]
        elif k == "dotPotency": dot = it["value"]
        elif k == "secondaryTargetFalloff": falloff = it["percent"]
        elif k == "duration": durs.append({"subject": it.get("subject"), "seconds": it.get("seconds"), "permanent": it.get("permanent", False)})
        elif k == "grantsEffect": grants.append({"name": it.get("name"), "target": it.get("target"), "trigger": it.get("trigger")})
        elif k == "requirement": reqs.append(it.get("conditions") or it.get("text"))
        elif k == "gaugeGain": gg.append({"resource": it.get("resource"), "amount": it.get("amount")})
        elif k in ("gaugeSpend", "gaugeDrain"): gs.append({"resource": it.get("resource"), "amount": it.get("amount"), "drain": k == "gaugeDrain"})
        elif k == "procChance": procs.append({"percent": it.get("percent"), "trigger": it.get("trigger")})
        elif k == "percentEffect": pct.append({"text": it.get("text"), "percent": it.get("percent")})
        elif k == "shield": shields.append({"percent": it.get("percent"), "basis": it.get("basis")})
        elif k == "charges": charges = it.get("value")
        elif k in ("attack", "healDescriptor", "shieldDescriptor", "healOverTimeDescriptor", "note", "notHotbarAssignable"): pass
        else: misc.append({k2: v for k2, v in it.items() if k2 not in ("confidence",)})
    # attach DoT duration: first duration whose subject mentions 持續傷害 or follows dotPotency
    dot_dur = next((d["seconds"] for d in durs if d.get("subject") and "持續傷害" in d["subject"] and d.get("seconds")), None)
    hot_dur = next((d["seconds"] for d in durs if d.get("subject") and ("恢復" in d["subject"] or d["subject"] == "hot") and d.get("seconds")), None)
    if dot and not dot_dur:
        dot_dur = next((d["seconds"] for d in durs if d.get("seconds")), None)
    if hot and not hot_dur:
        hot_dur = next((d["seconds"] for d in durs if d.get("seconds")), None)
    if not dot:
        lines = (b["text"] or "").split("\n")
        for i, ln in enumerate(lines):
            m = re.match(r"^\s*威力：(\d+)\s*持續時間：(\d+)秒", ln)
            prev = lines[i - 1] if i else ""
            if m and i and ("追加效果：" in prev or "持續傷害" in prev) and "恢復" not in prev:
                dot = int(m.group(1)); dot_dur = int(m.group(2))
                misc.append({"kind": "dotFromLinePair", "sourceSpan": prev.strip() + " / " + ln.strip(), "provenance": "T1-regex(derive)"})
                if pot == dot and sum(1 for x in items if x["kind"] == "potency") < 2:
                    pot = None
                break
    shape = None
    for it in items:
        if it["kind"] == "attack": shape = it.get("shape"); break
    aoe = bool(sheet.get("effectRangeMeters")) or (shape not in (None, "single"))
    unparsed = [u["residue"] for u in b.get("unparsedFragments", [])]
    ex = extra("\n".join(unparsed)) if unparsed else []
    if unparsed:
        ex += extra_text(b["text"] or "", ex)
    still = residue_left(unparsed, ex)
    e.update({"potency": pot, "comboPotency": combo, "positional": pos, "conditionalPotency": cond,
              "falloffPercent": falloff, "aoe": aoe, "dot": {"potency": dot, "seconds": dot_dur} if dot else None,
              "heal": heal, "hot": {"potency": hot, "seconds": hot_dur} if hot else None, "shields": shields,
              "durations": durs, "grants": grants, "requires": reqs, "gaugeGain": gg, "gaugeSpend": gs, "procs": procs,
              "percentEffects": pct, "charges": charges, "other": misc, "extra": ex, "unparsed": still,
              "lineCoverage": b.get("lineCoverage")})
    return e


def build():
    idx = json.load(open(os.path.join(GEN, "index.json"), encoding="utf-8"))
    jobs = {}; cov = {"perJob": {}, "unparsedSamples": collections.Counter()}
    for j in idx["jobs"]:
        ab = j["abbr"]; d = os.path.join(GEN, ab.lower())
        acts = json.load(open(os.path.join(d, "actions.json"), encoding="utf-8"))["actions"]
        trs = json.load(open(os.path.join(d, "traits.json"), encoding="utf-8"))["traits"]
        sts = json.load(open(os.path.join(d, "statuses.json"), encoding="utf-8"))["statuses"]
        A = []; nb = nfull = nun = nunx = 0
        for a in acts:
            s = a["sheet"]
            cost = s.get("primaryCost") or {}
            interp = cost.get("interpretation") or {}
            rec = {"id": a["id"], "name": a["name"], "ownedByJob": a["owner"]["ownedByThisJob"] or a["owner"]["ownedByBaseClass"],
                   "roleAction": a["flags"]["roleAction"], "limitBreakTier": a["flags"]["limitBreakTier"],
                   "playerAction": a["flags"]["isPlayerAction"], "conditionalOnly": a["flags"]["conditionalOnly"],
                   "level": s["unlockLevel"], "quest": (s.get("unlockQuest") or {}).get("id") if isinstance(s.get("unlockQuest"), dict) else s.get("unlockQuest"),
                   "category": (s.get("actionCategory") or {}).get("name"), "gcd": s["gcd"], "cast": s["castSeconds"],
                   "recast": s["recastSeconds"], "cdGroup": s["cooldownGroup"], "cdGroup2": s.get("additionalCooldownGroup"),
                   "maxCharges": s["maxCharges"],
                   "cost": {"type": cost.get("type"), "value": cost.get("value"), "mp": interp.get("amount") if interp.get("resource") == "MP" else None,
                            "requiresStatus": (interp.get("requiresStatus") or {}).get("name")},
                   "secondaryCost": s.get("secondaryCost"),
                   "range": s["rangeMeters"], "radius": s["effectRangeMeters"], "castType": s.get("castType"),
                   "targets": [k for k, v in (s.get("targets") or {}).items() if v],
                   "comboFrom": s.get("comboPredecessor"), "preservesCombo": s.get("preservesCombo"),
                   "procStatus": (s.get("procStatus") or {}).get("name"), "statusGainSelf": s.get("statusGainSelf"),
                   "replacedBy": [{"id": r["replacement"]["id"], "name": r["replacement"]["name"], "level": (r.get("trait") or {}).get("level"), "trait": (r.get("trait") or {}).get("id")}
                                  for r in a["replacements"]["replaceAction"]],
                   "followUps": a["replacements"].get("followUps"), "followsFrom": a["replacements"].get("followsFrom"),
                   "statusesGranted": [{"name": g["name"], "ids": [c["id"] for c in g.get("statusCandidates", [])], "seconds": g.get("durationSeconds")} for g in a["statuses"]["granted"]],
                   "brackets": [norm_bracket(b, s) for b in a["parsed"]["levelBrackets"]]}
            for b in rec["brackets"]:
                nb += 1
                if not b["unparsed"] and not a["parsed"]["levelBrackets"][rec["brackets"].index(b)].get("unparsedFragments"): nfull += 1
                if a["parsed"]["levelBrackets"][rec["brackets"].index(b)].get("unparsedFragments"): nun += 1
                if b["unparsed"]:
                    nunx += 1
                    for u in b["unparsed"]: cov["unparsedSamples"][u[:40]] += 1
            A.append(rec)
        T = []
        for t in trs:
            p = t["parsed"]
            ex = extra(t["description"])
            un = [u["residue"] for u in p.get("unparsedFragments", [])]
            still = residue_left(un, ex)
            T.append({"id": t["id"], "name": t["name"], "level": t["sheet"]["level"], "quest": (t["sheet"].get("quest") or {}).get("id"),
                      "text": t["description"], "mentions": p.get("mentionsActions"), "modifications": p.get("modifications"),
                      "items": p.get("items"), "extra": ex, "unparsed": still})
        S = []
        for st in sts:
            S.append({"id": st["id"], "name": st["name"], "text": st["sheet"]["description"], "maxStacks": st["sheet"]["maxStacks"],
                      "category": st["sheet"]["statusCategory"], "extra": extra(st["sheet"]["description"]),
                      "durationFromActionText": sorted({l.get("durationSeconds") for l in st.get("links", []) if l.get("durationSeconds")})})
        jobs[ab] = {"id": j["id"], "role": j["role"], "parent": j["parentAbbr"], "startingLevel": j["startingLevel"],
                    "unlockQuest": j["unlockQuestId"], "limitBreakActionIds": j["limitBreakActionIds"], "actions": A, "traits": T, "statuses": S}
        tun = sum(1 for t in T if t["unparsed"])
        cov["perJob"][ab] = {"actions": len(A), "brackets": nb, "bracketsWithUnparsedBefore": nun, "bracketsWithUnparsedAfter": nunx,
                             "traits": len(T), "traitsWithUnparsedAfter": tun,
                             "potencyKnown": sum(1 for a in A for b in a["brackets"] if b["potency"] or b["heal"] or b["dot"] or b["hot"] or b["shields"])}
    tot = {k: sum(v[k] for v in cov["perJob"].values()) for k in ("actions", "brackets", "bracketsWithUnparsedBefore", "bracketsWithUnparsedAfter", "traits", "traitsWithUnparsedAfter")}
    cov["totals"] = tot
    cov["unparsedSamples"] = cov["unparsedSamples"].most_common(80)
    cov["connectiveFragmentsDropped"] = CONN_DROPPED.most_common()
    nk = collections.Counter(); tk = collections.Counter(); tr = collections.Counter()
    for jj in jobs.values():
        for a in jj["actions"]:
            for b in a["brackets"]:
                for x in b["extra"]: nk[x["kind"]] += 1
        for t in jj["traits"]:
            for x in t["extra"]: tk[x["kind"]] += 1
            for u in t["unparsed"]: tr[u[:60]] += 1
    cov["extraKindCounts"] = {"brackets": dict(nk.most_common()), "traits": dict(tk.most_common())}
    cov["traitUnparsedSamples"] = tr.most_common(60)
    atomic_dump({"schema": "derive-skills v1", "client": "TC 2026.11.05 (7.3)", "basis": "data/jobs/generated (ActionTransient/TraitTransient/Status text + Action columns) + derive regexes; label T1",
               "jobs": jobs}, os.path.join(OUT, "skills.json"), indent=0)
    atomic_dump(cov, os.path.join(OUT, "parse-coverage.json"), indent=1)
    print(json.dumps(tot))


if __name__ == "__main__":
    build()
