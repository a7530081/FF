"""Render one queue per ARR quest, sorted by the earliest applicable city station."""
import json
from pathlib import Path

ARR = Path(__file__).resolve().parent


def generate():
    rows = json.loads((ARR / 'quest-status.json').read_bytes())
    lines = ['# 台服實機批次', '', '三城站號是各城路線中的位置。每個任務只排一次；不同起始職業依實際分支選擇。OPEN 的工作先找證據，逐步接受、推進與回報都應由同一場次支持。', '',
             '|站號／分類|任務與操作|通過條件與先查位置|','|---|---|---|']
    names = {'uldah':'烏','gridania':'格','limsa':'利'}
    for r in rows:
        if r['stations']:
            location = ' '.join(names[c]+str(n) for c,n in r['stations'].items())
        else:
            location = {'class':'職業','other':'其他','main':'主線'}[r['kind']]
        steps = r['steps']
        sample = next((s for s in steps if s['kind'] not in ('accept','report','talk')), steps[0] if steps else {})
        action = f"核對 seq {sample['seq']} {sample['kind']}" if sample else '確認原生接取及完成條件'
        targets = [str(x) for x in sample.get('objects',[]) + sample.get('actors',[]) if x]
        if targets:
            action += '，目標 ' + '、'.join(targets)
        source = f"scenes/{r['id']}.json 的 interactions[].headScene／playPlan" if 'scene-order' in r['graphGapsAtRoadmapBaseline'] else f"definitions-e25d.json 的 questId={r['id']}、steps[].seq／type"
        if r.get('coverage'):
            checks = []
            for item in r['coverage']:
                fields = item['fields']
                detail = ''
                if 'battle' in fields:
                    detail = f" QB{fields['battle']}"
                elif 'cfc' in fields:
                    detail = f" CFC{fields['cfc']}／區域 {fields['territory']}"
                elif fields.get('measure'):
                    detail = '，優先互動 ' + '、'.join(map(str, fields['measure']))
                elif 'category' in fields:
                    detail = '，' + fields['category']
                checks.append(item['observe'] + detail)
            action += '。' + '；'.join(dict.fromkeys(checks))
            source = '；'.join(dict.fromkeys(e['inspect'] for e in r['coverage']))
        lines.append(f"|{location}|{r['id']} {r['name']}，{action}|同場確認正確目標、完成條件與更新後的階段；失敗先查 {source}。|")
    return '\n'.join(lines)+'\n'


if __name__ == '__main__':
    (ARR / 'live-batch.md').write_text(generate(), encoding='utf-8')
