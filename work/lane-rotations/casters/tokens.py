# -*- coding: utf-8 -*-
# token -> TC status name (resolved to Status row ids from data/jobs/generated/*/statuses.json) or ('engine', note) when no Status row exists / is not name-resolvable.
TOKEN_MAP = {
 'buff:thunderhead': '雲砧', 'buff:firestarter': '火苗', 'buff:ley_lines': '黑魔紋', 'buff:triplecast': ('engine', 'no Status row found by name (三連詠唱 absent from extract); the engine tracks Triplecast charges'),
 'buff:swiftcast': '即刻詠唱', 'buff:dualcast': ('engine', 'RDM 連續魔法 not found in Status extract by name; engine flag set after a hard-cast'),
 'buff:acceleration': ('engine', '促進 not found by name; engine flag'),
 'buff:verfire_ready': '赤火焰預備', 'buff:verstone_ready': '赤巨岩預備', 'buff:grand_impact_ready': '顯貴衝擊預備', 'buff:thorned_flourish_ready': '荊棘環繞預備',
 'buff:prefulgence_ready': '光芒四射預備', 'buff:searing_flash_ready': '灼熱之閃預備', 'buff:slipstream_ready': '螺旋氣流預備', 'buff:crimson_cyclone_ready': '深紅旋風預備',
 'buff:crimson_strike_ready': '深紅強襲預備', 'buff:mountain_buster_ready': '山崩預備', 'buff:solar_heal_ready': '日光普照預備', 'buff:further_ruin': '超毀滅預備',
 'buff:dreadwyrm': '龍神附體', 'buff:bahamut': '龍神附體', 'buff:phoenix': '鳳凰附體', 'buff:solar_bahamut': ('engine', 'Solar Bahamut state (Lv100): no distinct name-resolved Status row; engine flag shared with 龍神附體 family'),
 'buff:ruby_arcanum': ('engine', 'SMN arcana statuses not found by name; engine tracks arcanum slots (gauge RUBY/TOPAZ/EMERALD)'),
 'buff:topaz_arcanum': ('engine', 'see ruby_arcanum'), 'buff:emerald_arcanum': ('engine', 'see ruby_arcanum'),
 'buff:aetherhue_1': '乙太色調', 'buff:aetherhue_2': '乙太色調II', 'buff:subtractive_palette': '減色混合', 'buff:subtractive_ready': '減色混合預備',
 'buff:hammer_time': '重錘連擊', 'buff:starry_muse': '星空構想', 'buff:star_prism_ready': '天星棱光預備', 'buff:rainbow_bright': '彩虹點滴效果提高',
 'buff:moogle_portrait': '莫古利標識', 'buff:madeen_portrait': '馬蒂恩標識', 'buff:tempera_coat': '坦培拉塗層',
 'dot_remaining:thunder': ('engine', 'own Thunder DoT; Status id differs per Thunder tier (雷電 1324/中雷電 2075/高階雷電 3871/高階中雷電 3872 plus unnamed tiers): engine matches any of them'),
 'gauge:AF': '星極火', 'gauge:UI': '靈極冰', 'gauge:POLY': '通曉', 'gauge:PARADOX': '悖論水晶',
 'gauge:UH': ('engine', '靈極心 not found by name; Umbral Hearts counter kept by the engine'), 'gauge:AS': ('engine', '星極魂 not found by name; Astral Soul counter'),
 'gauge:ATTUNE': ('engine', 'SMN attunement slots 0-3 / duration'), 'gauge:RUBY': ('engine', 'SMN ruby arcanum slot'), 'gauge:TOPAZ': ('engine', 'SMN topaz slot'),
 'gauge:EMERALD': ('engine', 'SMN emerald slot'), 'gauge:AETHERFLOW': '乙太超流', 'gauge:BLACK': ('engine', 'RDM black mana 0-100'), 'gauge:WHITE': ('engine', 'RDM white mana 0-100'),
 'gauge:PALETTE': ('engine', 'PCT palette gauge 0-100'), 'gauge:WHITE_PAINT': ('engine', 'PCT white paint 0-5 (white paint status not found by name)'), 'gauge:BLACK_PAINT': ('engine', 'PCT black paint 0-5'),
 'lower_mana:black': ('engine', 'derived: black mana < white mana'), 'lower_mana:white': ('engine', 'derived: white mana < black mana'),
}
def resolve(gen_root, jobs=('thm','blm','acn','smn','rdm','pct','blu')):
    import json
    by = {}
    for j in jobs:
        for s in json.load(open('%s/%s/statuses.json' % (gen_root, j), encoding='utf8'))['statuses']:
            by.setdefault(s['name'], set()).add(s['id'])
    out = {}
    for tok, v in TOKEN_MAP.items():
        if isinstance(v, tuple): out[tok] = dict(kind='engine', note=v[1])
        else:
            ids = sorted(by.get(v, []))
            out[tok] = dict(kind='status', tc_name=v, status_ids=ids, **({} if ids else {'unresolved': True}))
    return out
