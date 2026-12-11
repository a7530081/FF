import sys,json,re
sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel as L
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
bn=L.read_sheet(R,'BNpcName',None).rows
print(len(bn), list(bn[8076].items())[:4])
br=L.read_sheet(R,'AOZContentBriefingBNpc',None).rows
boss=L.read_sheet(R,'AOZBoss',None).rows
cont=L.read_sheet(R,'AOZContent',None).rows
cfc=L.read_sheet(R,'ContentFinderCondition',None).rows
cfcid={}
for i,r in cfc.items():
    if str(r['Column43']).startswith('aoz'): cfcid[int(r['Column43'][3:])]=(i,r['Column0'])
def nm(i): return bn.get(i,{}).get('Column0')
out=[]
for s in range(1,33):
    c=cont[s]
    acts=[]
    for k in ('Column6','Column7','Column8'):
        b=c[k]
        if b:
            br_row=boss[b]['Column0']
            acts.append({'aozBossRow':b,'briefingRow':br_row,'bnpcNameId':br[br_row]['Column0'],'name':nm(br[br_row]['Column0']),'rank':br[br_row]['Column3'],'bossC1':boss[b]['Column1']})
    print(s,cfcid[s],c['Column0'],c['Column1'],c['Column2'],c['Column4'],c['Column5'],acts)
