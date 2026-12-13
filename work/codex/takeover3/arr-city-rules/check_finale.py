"""Verify TC finale identifiers and transitions. Run at the repo root with python -I -B."""
from pathlib import Path
import json
import math
import struct
import sys

sys.path.insert(0, 'work/quest-data')
import common as C


def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))


def sheet(name):
    return C.S.read(C.EXD, name, C.SCHEMAS[name])


lua = read('data/story/scenes/70058.json')
values = {k:v.get('value') for k,v in lua['defines'].items()}
scenes = {s['scene']:s['steps'] for s in lua['scenes']}
cfc, ic, zone = (sheet(n) for n in ('ContentFinderCondition','InstanceContent','TerritoryType'))
levels = sheet('Level')


def accepted(hook, seq, tail):
    return any(x.get('args') == [True] and x.get('condition','').endswith(f'== SEQ_{seq} and {tail}')
               for x in lua['hooks'][hook]['steps'])


for seq, token, finder, content, territory, minutes, scene in [
        (2,'INSTANCEDUNGEON0',16,86,1044,120,2),
        (4,'INSTANCEDUNGEON1',830,20082,1048,60,10),
        (6,'QUESTBATTLE0',867,5061,1052,60,24)]:
    assert values[token] == content == cfc[finder]['Content']
    assert cfc[finder]['TerritoryType'] == territory
    assert ic[content]['TimeLimitmin'] == minutes and ic[content]['ContentFinderCondition'] == finder
    assert cfc[finder]['ClassJobLevelRequired'] == cfc[finder]['ClassJobLevelSync'] == 50
    assert accepted('IsAcceptDirectorResult',seq,'p3 == DIRECTOR_RESULT_ID_INSTANCE_CONTENT and ... == '+token)
    method = 'YesNoQuestBattle' if seq == 6 else 'LogMessageContentOpen'
    assert any(x['method']==method and x['args'][0]=={'define':token} for x in scenes[scene])
    assert zone[territory]['Bg'] == zone[1053]['Bg']
    print(seq, finder, content, territory, cfc[finder]['Name'])

for seq, token, target in [(3,'TERRITORYTYPE0',1053),(5,'TERRITORYTYPE0',1053),(7,'TERRITORYTYPE2',212)]:
    assert values[token]==target and accepted('IsAcceptEvent',seq,
        'p3 == BASE_ID_TERRITORY_TYPE and p2 == OBJ_KIND_PC and p0:GetCurrentTerritoryType() == '+token)
assert accepted('IsAcceptEvent',6,'p3 == ACTOR5')
assert levels[9164247]['Object']==values['ACTOR5']==1039201 and levels[9164247]['Territory']==1053
markers = read('state/conversion-cache/territories/w1d5/scene/markers.json')['markers']
pops = {x['InstanceId']:x for x in markers['popRanges']}
for i, rid in enumerate((9168838,9163576,9163577,4332881)):
    row = levels[rid]
    assert values[f'POPRANGE{i}']==rid and row['Type']==40 and row['Territory']==(212 if i==3 else 1053)
    if i!=3:
        assert all(abs(row[k]-p)<0.01 for k,p in zip('XYZ',pops[rid]['matrix'][12:15]))
assert any(x['method']=='PlayStaffRoll' for x in scenes[30])
assert any(x['method']=='QuestReward' for x in scenes[36])
# The trial reuses the supplied 1044 placements. Never assume the modern bodies
# share the old model or that the three deaths are a native director result.
layout = read('data/original-client/spawns/encounters/1044.json')
assert layout['territory']['territoryType']==1044 and layout['territory']['bg']=='w1d5'
assert layout['x_arr']['contentFinderCondition']['contentFinderConditionId']==16
placement = {p['instanceId']:(g,p) for g in layout['ambient'] for p in g['points']}
actors = [(4304853,2134,1972,14450,6),(4305469,2135,1437,14451,2),(4305650,2136,1441,14453,2)]
def rows(table,keys):
    return C.S.read(C.EXD,table,Path(f'state/test-work/story-schemas/{table}.yml'),rows=set(keys))
names16 = rows('BNpcName',[2134,2135,2136])
base16 = rows('BNpcBase',[1972,1437,1441,14450,14451,14453,410,2032])
for site,name,base,modern,rank in actors:
    g,p = placement[site]
    assert g['bnpcName']['id']['value']==name and g['bnpcBase']['value']==base
    assert g['bnpcName']['tcName']['value']==names16[name]['Singular']
    assert p['layer']=='LVD_bnpc_mboss_01' and base16[base]['Rank']==rank
    assert all(base16[base][k]==base16[modern][k] for k in ('BNpcCustomize','NpcEquip'))
    print('IC86 adapted',site,name,names16[name]['Singular'],base,'model',base16[base]['ModelChara'],'vs',base16[modern]['ModelChara'])
assert base16[410]['Rank']==base16[2032]['Rank']==0
for site,bound in [(4304853,.10),(4329522,12)]:
    dist = math.dist(placement[site][1]['position'],pops[9058472]['position'])
    assert dist<bound and (site==4304853 or dist>11)
door, = [x for x in markers['eventRanges'] if x['InstanceId']==9058465]
assert math.dist(door['position'],read('data/original-client/duties/cfc-16.json')['entrance']['marker']['position'])<.001
# Managed SG is a location cross-check only. No modern enemy binding follows from VFX.
assert ic[5061]['ContentDirectorManagedSG'] == 88
raw = (C.EXD/'ContentDirectorManagedSG_0.exd').read_bytes()
index_size = struct.unpack_from('>I',raw,8)[0]
offset = dict(struct.iter_unpack('>II',raw[32:32+index_size]))[88]
size,n = struct.unpack_from('>IH',raw,offset)
assert n == 1 and struct.unpack_from('>HIB',raw,offset+6) == (0,9142217,0)
effect, = [x for x in markers['vfx'] if '/9142217/' in x['id']]
legacy = read('data/original-client/spawns/encounters/1044.json')['ambient']
boss, = [g for g in legacy if g['groupKey']=='1044.ambient.2143.1976']
point, = boss['points']
assert point['instanceId']==4305720 and point['level']==50 and point['layer']=='LVD_bnpc_boss_02'
assert boss['bnpcBase']['value']==1976 and boss['bnpcName']['id']['value']==2143
assert boss['bnpcBase']['tier']=='legacy_layout_candidate'
def battle_row(table,key):
    return C.S.read(C.EXD,table,Path(f'state/test-work/story-schemas/{table}.yml'),rows={key})[key]
base = battle_row('BNpcBase',1976)
assert base['ModelChara']==547 and base['Rank']==2
name = battle_row('BNpcName',2143)['Singular']
assert name == boss['bnpcName']['tcName']['value']
trial = read('data/original-client/quest-battles/instance-qb5061.json')['battles'][0]
enemy, = trial['enemies']
assert (trial['questId'],trial['questBattleId'],trial['cfc'],trial['territoryTypeId'])==(70058,5061,867,1052)
assert (trial['hostTerritoryId'],trial['hostBg'],trial['promptScene'],trial['requestKind'])==(1044,'w1d5',24,11)
assert trial['start']['levelRow']==9163577
assert trial['start']['position']==[levels[9163577][k] for k in 'XYZ']
assert trial['start']['yaw']==levels[9163577]['Yaw']
assert (enemy['levelRow'],enemy['bnpcBaseId'],enemy['bnpcNameId'],enemy['name'])==(4305720,1976,2143,name)
assert enemy['position']==point['position'] and enemy['yaw']==point['rotationRad']
gap = math.dist(effect['position'],point['position'])
assert gap < .05
print('5061 legacy candidate only:',name,'4305720 vs SG88/9142217',round(gap,4),'m')
# Two same-name actors. SG87 confirms the rooms, not the phase controller.
assert ic[20082]['ContentDirectorManagedSG']==87
offset = dict(struct.iter_unpack('>II',raw[32:32+index_size]))[87]
size,n = struct.unpack_from('>IH',raw,offset)
assert n==6
ids = [struct.unpack_from('>HIB',raw,offset+6+i*10) for i in range(n)]
trial830 = read('data/original-client/spawns/encounters/1048.json')
assert trial830['territory']==dict(territoryType=1048,bg='w1d5')
assert trial830['x_arr']['contentFinderCondition']['contentFinderConditionId']==830
assert len(trial830['ambient'])==2
for i,(site,base_id,sound,pop) in enumerate([(4305689,1974,9280280,4305699),(4305719,1975,9302224,4305700)]):
    assert (4+i,sound,0) in ids
    anchor, = [x for x in markers['sounds'] if f'/{sound}/' in x['id']]
    g,p = placement[site]
    t = trial830['ambient'][i]
    pt, = t['points']
    assert t['sourceGroup']==g['groupKey']==f'1044.ambient.2137.{base_id}'
    assert t['groupKey']==f'1048.ambient.2137.{base_id}'
    assert pt and all(p[k]==v for k,v in pt.items())
    assert pt['instanceId']==site and pt['layer']==f'LVD_bnpc_boss_0{i+1}' and pt['level']==50
    assert t['bnpcBase']==g['bnpcBase'] and t['bnpcBase']['value']==base_id
    assert t['bnpcName']==g['bnpcName'] and t['bnpcName']['id']['value']==2137
    assert t['bnpcName']['tcName']['value']==battle_row('BNpcName',2137)['Singular']
    actor = battle_row('BNpcBase',base_id)
    assert actor['ModelChara']==307 and actor['Rank']==t['x_arr']['bnpcBaseSheet']['value']['rank']==2
    gap = math.dist(anchor['position'],pt['position'])
    approach = math.dist(pops[pop]['position'],pt['position'])
    assert gap<16 and 25<approach<35
    print('IC20082 adapted',site,base_id,'SG87 distance',round(gap,2),'pop',pop,round(approach,2))
# Guide and companion paths independently refer to the same CFC.
dawn = C.S.read(C.EXD,'DawnContent')
objects = C.S.read(C.EXD,'EObj',rows={2002710,2002711,2012614,2002544,2012580})
groups = C.S.read(C.EXD,'ArrayEventHandler',rows={854588,854589,854623})
guides = C.S.read(C.EXD,'InstanceContentGuide')
for zone_id,site,obj,group,guide,companion,finder in [
        (147,4374399,2002710,854623,1900559,210,15),
        (147,4374400,2002711,854588,1900806,211,16),
        (1053,9168841,2012614,854589,1900807,212,830)]:
    local = read(f'data/original-client/npcs/{zone_id}.json')
    assert any(o['instanceId']==site and o['eobjBaseId']==obj for o in local['eobjs'])
    assert (levels[site]['Type'],levels[site]['Territory'],levels[site]['Object'])==(45,zone_id,obj)
    assert objects[obj]['Column9']==group and guide in groups[group].values()
    assert guides[guide]['Column0']==cfc[finder]['Content']
    assert (dawn[companion]['Column0'],dawn[companion]['Column10'])==(finder,obj)
    print('guide',site,obj,group,guide,finder)
assert 1900839 in groups[854588].values() and guides[1900839]['Column0']==20013
assert all(objects[k]['Column9']==70058 for k in (2002544,2012580))
print('OPEN: exact pop selection, scene order, encounter controllers, client transitions.')
