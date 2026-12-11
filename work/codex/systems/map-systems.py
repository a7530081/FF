"""Measure table row keys and three reference claims against local TC EXH/EXD; build the system map."""
import argparse
import gzip
import hashlib
import json
import re
import struct
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'tools/job_audit'))
from local_excel import read_sheet

GAME=Path('D:/Download/FINAL FANTASY XIV TC')
TABLES=GAME/'素材提取/named_tables/exd'
REF=GAME/'FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog'
BASE='3c5cfe3'
ELIGIBLE={'shops','teleport','mounts','crafting','gathering','repair'}
CHECKED={'shops':('src/Reimagined.Runs/ShopCatalog.cs','ShopCatalog','tests/Reimagined.Quests.Checks/Program.cs','ShopCatalog.Load'),
         'teleport':('src/Reimagined.Runs/TravelFares.cs','Travel','tests/Reimagined.Travel.Checks/Program.cs','teleport'),
         'mounts':('work/original-client-run/bridge_front.py','mount','work/original-client-run/test_mount_actions.py','mount'),
         'emotes':('work/original-client-run/bridge_front.py','CT_EMOTE','work/original-client-run/test_e19_front.py','CT 500'),
         'weather':('work/original-client-run/weather_front.py','def weather_for','work/original-client-run/weather_front.py','def weather_for')}


def git(*args):
    return subprocess.check_output(['git','-c',f'safe.directory={ROOT.as_posix()}','-C',str(ROOT),*args])


@lru_cache(None)
def sheet(name):
    header=TABLES/(name+'.exh')
    ref=REF/'schema'/(name+'.json')
    row={'table':name,'reference':'legacy/r6/catalog/schema/'+name+'.json'}
    if not header.exists() or not ref.exists():
        row['open']='本機缺資料表或參考結構'
        return row
    b=header.read_bytes()
    nc,np,nlang=struct.unpack_from('>HHH',b,8)
    spec=json.loads(ref.read_bytes())
    cols=list(struct.iter_unpack('>HH',b[32:32+nc*4]))
    fields=[f for f in spec['fields'] if isinstance(f.get('original_index'),int)]
    valid=[f for f in fields if f['original_index']<len(cols) and
           cols[f['original_index']]==(f.get('original_type_code'),f.get('original_offset'))]
    pbase=32+nc*4
    langs=[struct.unpack_from('<H',b,pbase+np*8+j*2)[0] for j in range(nlang)]
    keys=0
    subrows=0
    missing=[]
    for i in range(np):
        page=struct.unpack_from('>I',b,pbase+i*8)[0]
        path=TABLES/f'{name}_{page}_tc.exd'
        if 8 not in langs or not path.exists():path=TABLES/f'{name}_{page}.exd'
        if not path.exists():
            missing.append(page)
            continue
        with path.open('rb') as fp:
            head=fp.read(32)
            if head[:4]!=b'EXDF':raise ValueError(str(path))
            length=struct.unpack_from('>I',head,8)[0]
            offsets=list(struct.iter_unpack('>II',fp.read(length)))
            keys+=len(offsets)
            if b[17]==2:
                for _,offset in offsets:
                    fp.seek(offset+4)
                    subrows+=int.from_bytes(fp.read(2),'big')
            else:subrows+=len(offsets)
    row.update(keys=keys,rows=subrows,missingPages=missing,fields=[f['name'] for f in valid[:9]],
               comparisons=dict(headerHashMatches=hashlib.sha256(b).hexdigest()==spec.get('header_sha256'),
                                columns=[nc,spec['column_count']],rows=[subrows,spec['row_count']],
                                fieldLayouts=[len(valid),len(fields)]))
    # Use existing TC row reader only for simple rows; no inferred field values in subrow sheets.
    values_path=REF/spec['data_file']
    numeric=[f for f in valid if f.get('original_type_code') in (3,4,5,6,7,10,11) and not f['name'].startswith('Unknown')]
    if b[17]!=2 and numeric and values_path.is_file():
        with gzip.open(values_path,'rt',encoding='utf8') as fp:
            for i,line in enumerate(fp):
                rec=json.loads(line)
                used=[f for f in numeric if rec['values'][f['original_index']] not in (0,None,'')][:3]
                if used:
                    keys_read={f['original_index'] for f in used}
                    measured=read_sheet(TABLES,name,row_ids={rec['row_id']},source_columns=keys_read)
                    source=measured.rows.get(rec['row_id'],{})
                    by_index={c['sourceColumn']:c['name'] for c in measured.columns}
                    row['sample']=[dict(id=rec['row_id'],field=f['name'],local=source.get(by_index[f['original_index']]),
                                        ref=rec['values'][f['original_index']]) for f in used]
                    break
                if i>=24:break
    return row


def map_systems():
    # Pin all source references and the opcode dictionary to the same main revision.
    paths=git('ls-tree','-r','--name-only',BASE,'src','work/original-client-run','tests').decode().splitlines()
    paths=[p for p in paths if (p.startswith('src/') and not p.startswith('src/Reimagined.Client/') or p.startswith('work/original-client-run/') and p.count('/')==2 or p.startswith('tests/')) and p.endswith(('.cs','.py'))]
    # Batch-read tracked source via a single cat-file process.
    req=b''.join((BASE+':'+p+'\n').encode() for p in paths)
    proc=subprocess.run(['git','-c',f'safe.directory={ROOT.as_posix()}','-C',str(ROOT),'cat-file','--batch'],input=req,capture_output=True,check=True)
    from io import BytesIO
    stream=BytesIO(proc.stdout)
    docs={}
    for p in paths:
        length=int(stream.readline().split()[2])
        docs[p]=stream.read(length).decode('utf8','replace').splitlines()
        stream.read(1)
    op=json.loads(git('show',BASE+':data/original-client/opcodes-tc-7.3.json'))
    protocols=[(side,r) for side in ('client_zone','server_zone') for r in op[side]]
    rows=[]
    for line in (HERE/'system-scope.txt').read_text('utf-8-sig').splitlines():
        if not line or line.startswith('#'):continue
        slug,title,tables,word,priority,offline,behavior,state,live=line.split('|')
        matches=[]
        for p,lines in docs.items():
            for num,text in enumerate(lines,1):
                if word.lower() in text.lower():
                    matches.append(dict(file=p,line=num))
                    break
        status='有零件沒接線' if matches else '完全沒有（所查規則與前端來源未見專用入口）'
        if slug in CHECKED:
            a,first,z,last=CHECKED[slug]
            located=[dict(file=p,line=next((i for i,t in enumerate(docs.get(p,[]),1) if key.lower() in t.lower()),None)) for p,key in ((a,first),(z,last))]
            if located[0]['line'] and located[1]['line']:
                matches=located+matches
                status='已接上並有檢查' if slug!='weather' else '有可重算天氣的前端程式'
        if slug=='repair':
            matches=[dict(file='src/Reimagined.Runs/ClientInventory.cs', line=next(i for i,t in enumerate(docs['src/Reimagined.Runs/ClientInventory.cs'],1) if 'Condition 30000' in t)),
                     dict(file='work/original-client-run/inventory_packets.py',line=next(i for i,t in enumerate(docs['work/original-client-run/inventory_packets.py'],1) if 'materia u16' in t))]
            status='有零件沒接線'
        messages=[]
        for side,item in protocols:
            label=item.get('name') or ''
            if word.lower() in label.lower():
                messages.append([side,item['opcode'],label])
        # Only expose measured packet names as carriers, never infer a request layout from a shared message.
        common = {'repair':('ItemInfo','UpdateInventorySlot'),'shops':('ItemInfo','InventoryTransactionFinish'),
                  'crafting':('ItemInfo','UpdateInventorySlot'),'gathering':('ItemInfo','UpdateInventorySlot'),
                  'market':('ItemInfo',),'glamour':('ItemInfo',),'loot':('ItemInfo',),'weather':('WeatherChange',),
                  'emotes':('ClientTrigger','ActorControlTarget'),'npc':('EventStart','EventPlay')}
        carriers = sorted({(side,item['opcode'],item['name']) for side,item in protocols
                           if item.get('name') in common.get(slug,()) and item.get('label')=='verified'})
        rows.append(dict(carriers=carriers,slug=slug,system=title,priority=int(priority),offline=int(offline),selected=slug in ELIGIBLE,
                         minimum=behavior,persistence=state,live=live,sourceStatus=status,
                         sources=matches[:4],search=word,tables=[sheet(t) for t in tables.split(',')],
                         protocolCandidates=messages,protocolStatus='OPEN，原生 opcode 存在需另證系統語意、方向及欄位'))
    return rows


if __name__=='__main__':
    rows=map_systems()
    rows.sort(key=lambda r:(-r['priority'],-r['offline'],r['slug']))
    (HERE/'systems.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(len(rows),'systems',sum(len(r['tables']) for r in rows),'table references')
