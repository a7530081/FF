"""Render the current checklist in slot order using the freshly native-verified rows."""
def render(here,source,msq):
    names=['蒼天之伊修加爾德','紅蓮之狂潮','漆黑的反叛者','曉月之終途','黃金的遺產']
    lines=['# 逐區風脈清單','','選擇所在區域，完成下列任務，再逐一調和該區野外風脈。清單內缺任一項，此提案都不開放該區飛行。各區獨立計算。野外位置是本機 Level 的世界座標 XYZ，保留一位小數；地圖 UI 另有顯示座標系統。任務依本機主線路線表標示，扣除主線後的條目仍是必需項目。']
    for version,expansion in enumerate(names,1):
        lines+=['',f'## {expansion}']
        for zone in (r for r in source if r['exVersion']==version):
            qs=[r for r in zone['currents'] if r['quest']]
            field=[r for r in zone['currents'] if not r['quest']]
            lines+=['',f"### {zone['name']}（區域 {zone['zone']}）",'',f"完成 {len(qs)} 個任務，調和 {len(field)} 處野外風脈。",'']
            for r in qs:
                flag='主線' if r['quest'] in msq else '主線以外'
                lines.append(f"- {r['questName']}（{flag}，任務 {r['quest']}）")
            if field:
                lines+=['','|野外風脈|世界位置 X、Y、Z|EObj／Level|','|---:|---|---|']
                for r in field:lines.append(f"|{r['current']}|"+'、'.join(f'{v:.1f}' for v in r['position'])+f"|{r['eobj']}／{r['level']}|")
    (here/'area-guide.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
