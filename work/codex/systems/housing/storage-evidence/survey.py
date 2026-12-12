"""Collect TC native UI text and housing table structure. Reads only local EXH/EXD."""
from pathlib import Path
import hashlib
import json
import re
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
sys.path.insert(0,str(ROOT/'tools/store'))
from exdio import EXD,Exh,load_page,read_col

SHEETS=('Addon','LogMessage','HowTo','HowToPage','HousingMateAuthority','HousingPileLimit','HousingIndoorTerritory','HousingPlacement','HousingUnplacement','HousingLandSet','HousingFurniture','HousingYardObject','HousingEmploymentNpcList','HousingMerchantPose','HousingPreset','HousingInterior','HousingRenovation','HouseRetainerPose','SelectString')
TERMS=re.compile('家具|傢俱|庭具|儲物室|收納|倉庫|雇員|僱員|許可權|房客|共享者|共用者|個人房間|私人房間|部隊房屋')
def write(name,data):
    (HERE/name).write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
def main():
    hits=[];meta={}
    custom=[p.relative_to(EXD).with_suffix('').as_posix() for p in (EXD/'custom').rglob('*.exh') if re.search(r'Housing|House|Apartment|Estate',p.stem,re.I)]
    for sheet in (*SHEETS,*sorted(custom)):
        if not (EXD/(sheet+'.exh')).exists():continue
        h=Exh(sheet)
        sig=hashlib.sha256(h.raw).hexdigest()
        cols=[i for i,(t,o) in enumerate(h.cols) if t==0]
        sample=[]
        meta[sheet]={'rows':h.rows,'variant':h.variant,'textColumns':cols,'sha256EXH':sig,'samples':sample}
        for start,_ in h.pages:
            _,page,_,rows=load_page(sheet,start)
            for n,_,_,sub,body in rows:
                if sheet.startswith(('Housing','HouseRetainer')) and len(sample)<5:
                    sample.append([n,sub,[read_col(h,body,c) for c in range(min(14,len(h.cols)))]])
                if h.variant!=1:continue
                for c in cols:
                    text=read_col(h,body,c)
                    if text and TERMS.search(text):
                        hits.append({'sheet':sheet,'row':n,'col':c,'page':page.name,'text':text})
    write('sources.json',meta)
    officer='custom/001/ComDefHousingOfficer_00136'
    keep={'LogMessage':{3319,3482,3483,3484,3485,3486,3489,4079},'Addon':{6853,8469},'HousingMateAuthority':{1},'HousingUnplacement':{11,12,13,14,15},officer:{137,140,146,147,148,149,150,151,152}}
    selected=[r for r in hits if r['row'] in keep.get(r['sheet'],set())]
    by={r['row']:r['text'] for r in selected if r['sheet']==officer}
    for row,names in {137:['房屋主人','購買或廢棄土地'],147:['200','20','300','30','400','40'],148:['100','個人房間','公寓'],149:['陸行鳥廄','私用乙太之光','拆除']}.items():
        assert all(n in by[row] for n in names)
    # Bind disallowed items by the TC item name and the actual yard-object item column.
    yards={}
    for start,_ in Exh('HousingYardObject').pages:
        h,_,_,rows=load_page('HousingYardObject',start)
        for n,_,_,_,body in rows:yards[read_col(h,body,6)]=n
    excluded={}
    for start,_ in Exh('Item').pages:
        h,_,_,rows=load_page('Item',start)
        for n,_,_,_,body in rows:
            name=read_col(h,body,9)
            if name in ('陸行鳥廄','私用乙太之光') and n in yards:excluded[n]=[name,yards[n]]
    assert excluded=={6600:['私用乙太之光',131094],7989:['陸行鳥廄',131129]}
    write('matches.json',dict(selected=selected,excluded=excluded))
if __name__=='__main__':main()
