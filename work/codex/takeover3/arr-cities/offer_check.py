"""Read-only front offer probe, from project root. No character or server."""
import json, os, re, sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0,'work/original-client-run')
import event_flow as ev
import bridge_front as bf

def probe():
    rows=json.loads(Path('work/codex/takeover3/arr-status/arr-quest-status-v3.json').read_bytes())['quests']
    cmd=Path('Play-Trial.cmd').read_text(encoding='utf-8-sig')
    base=dict(re.findall(r'(?im)^set (OF_\w+)=(.*)$',cmd))
    live=dict(re.findall(r'(?im)^\s+set "(OF_\w+)=(.*)"$',cmd.split('if "%OF_ARR_LIVE_ULDAH%"=="1" (')[1].split(')')[0]))
    base['OF_DUTY_WIRE']=re.search(r'if not defined OF_DUTY_WIRE set OF_DUTY_WIRE=(.*)',cmd)[1]
    configs={'default':{},'uldah':live,'limsa':{'OF_QUEST_TRIAL':'65643','OF_QB35':'1','OF_QUEST_EOBJ':'1'}}
    configs['gridania-forest'] = dict(OF_QUEST_TRIAL='65981,65711,69391,65665,65913,65915,65917,65923,65697,65983,65985,66043', OF_QB12='1', OF_ROOM_WARP='1', OF_QB14='1', OF_QUEST_EVENT_ENEMIES='1', OF_QB11='1', OF_QUEST_EOBJ='1',
                                      OF_QUEST_EOBJ_SPAWN='1', OF_QUEST_REPORT_TRADE='1')
    configs['limsa-acn'] = dict(configs['limsa'], OF_QUEST_TRIAL='65645,65643')
    configs['limsa-rescue'] = dict(configs['limsa-acn'], OF_QUEST_TRIAL='65643,65645,66002,66003',
        OF_QUEST_EMOTE='1', OF_QUEST_EOBJ_SPAWN='1', OF_QUEST_ALLOW_HANDOVER='1',
        OF_QUEST_REPORT_TRADE='1', OF_QUEST_VARS='1', OF_SCENES_NEW='1')
    configs['limsa-qb29'] = dict(configs['limsa-rescue'], OF_QUEST_TRIAL='65643,65645,66002,66003,66005,65938',
        OF_QUEST_BATTLE='instance', OF_DUTY='1', OF_QB_PROMPT='1', OF_QUEST_EVENT_ENEMIES='1')
    configs['limsa-light'] = dict(configs['limsa-qb29'], OF_QUEST_TRIAL='65643,65645,66002,66003,66005,65938,65939,65951,65949')
    configs['limsa-ship'] = dict(configs['limsa-light'], OF_QUEST_SHIP_PARTS='1')
    configs['limsa-qb24'] = dict(configs['limsa-ship'], OF_QB24='1',
        OF_QUEST_TRIAL=configs['limsa-ship']['OF_QUEST_TRIAL']+',65950')
    configs['limsa-qb36'] = dict(configs['limsa-qb24'], OF_QB36='1',
        OF_QUEST_TRIAL=configs['limsa-qb24']['OF_QUEST_TRIAL']+',66080')
    configs['limsa-dinner'] = dict(configs['limsa-qb36'], OF_ROOM_WARP='1',
        OF_QUEST_TRIAL=configs['limsa-qb36']['OF_QUEST_TRIAL']+',66081')
    configs['limsa-envoy'] = dict(configs['limsa-dinner'],
        OF_QUEST_TRIAL=configs['limsa-dinner']['OF_QUEST_TRIAL']+',66082')
    configs['uldah-ore'] = dict(live, OF_QUEST_TRIAL='66207,65843', OF_SCENES_NEW='1',
        OF_QUEST_VARS='1', OF_QUEST_EOBJ='1', OF_QUEST_EOBJ_SPAWN='1', OF_QUEST_EVENT_ENEMIES='1')
    jobs={'uldah':{1:66104,2:66105,7:66106},'gridania':{4:65621,5:65659,6:65660},'limsa':{3:65644,26:65645}}
    expected={('default','uldah'):(3,66207), ('default','gridania'):(4,65981),
              ('default','limsa'):(0,65643), ('uldah','uldah'):(7,65843), ('gridania','gridania'):(11,65913), ('limsa','limsa'):(6,66002)}
    configs['uldah-cookie'] = dict(configs['uldah-ore'], OF_QUEST_TRIAL='66207,65843,65856',
        OF_QB18_TRIAL='1', OF_QUEST_VARS_SEED='1', OF_QUEST_TRADE_MULTI='1', OF_QUEST_ALLOW_HANDOVER='1')
    configs['uldah-stone'] = dict(configs['uldah-cookie'], OF_QUEST_TRIAL='66207,65843,65856,66039',
        OF_QUEST_REPORT_TRADE='1')
    configs['uldah-baron'] = dict(configs['uldah-stone'], OF_QUEST_TRIAL='66207,65843,65856,66039,69389')
    configs['uldah-captain'] = dict(configs['uldah-baron'], OF_QUEST_TRIAL='66207,65843,65856,66039,69389,65872',
        OF_QB39='1')
    configs['uldah-envoy'] = dict(configs['uldah-captain'],
        OF_QUEST_TRIAL='66207,65843,65856,66039,69389,65872,66087,66088,66064', OF_QB38='1', OF_ROOM_WARP='1')
    for city,origin in [('uldah','uldah-envoy'),('limsa','limsa-envoy'),('gridania','gridania-forest')]:
        configs[city+'-sastasha']=dict(configs[origin],OF_QUEST_TRIAL=configs[origin]['OF_QUEST_TRIAL']+',65781',
                                       OF_DUTY_COMBAT='1',OF_DUTY='1')
        sea=configs[city+'-sastasha']
        configs[city+'-tamtara']=dict(sea,OF_QUEST_TRIAL=sea['OF_QUEST_TRIAL']+',66213')
        forest=configs[city+'-tamtara']
        configs[city+'-copperbell']=dict(forest,OF_QUEST_TRIAL=forest['OF_QUEST_TRIAL']+',66196',OF_QB44='1')
        mine=configs[city+'-copperbell']
        configs[city+'-recovery']=dict(mine,OF_QUEST_TRIAL=mine['OF_QUEST_TRIAL']+',66154',OF_QUEST_EVENT_ENEMIES='1',
            OF_QUEST_REPORT_TRADE='1',OF_QUEST_ALLOW_HANDOVER='1',OF_QUEST_TRADE_MULTI='1',OF_QUEST_VARS='1')
        camp=configs[city+'-recovery']
        configs[city+'-burial']=dict(camp,OF_QUEST_TRIAL=camp['OF_QUEST_TRIAL']+',66156',
            OF_QUEST_EOBJ='1',OF_QUEST_EOBJ_SPAWN='1',OF_QUEST_VARS_SEED='1')
        burial=configs[city+'-burial']
        configs[city+'-camp']=dict(burial,OF_QUEST_TRIAL=burial['OF_QUEST_TRIAL']+',66157,66158',
            OF_QUEST_RANGE='1',OF_QUEST_RANGE_FALLBACK='1')
        camp=configs[city+'-camp']
        configs[city+'-disguise']=dict(camp,OF_QUEST_TRIAL=camp['OF_QUEST_TRIAL']+',66110',OF_ROOM_WARP='1')
        configs[city+'-exchange']=dict(configs[city+'-disguise'],OF_QUEST_EXCHANGE='1',
            OF_QUEST_ALLOW_HANDOVER='1',OF_QUEST_REPORT_TRADE='1',OF_SCENES_NEW='1',OF_QUEST_VARS='1')
        exchange=configs[city+'-exchange']
        configs[city+'-ifrit']=dict(exchange,OF_QUEST_TRIAL=exchange['OF_QUEST_TRIAL']+',65879',OF_QB45='1',
            OF_QB_PROMPT='1',OF_QUEST_BATTLE='instance',OF_DUTY='1',OF_DUTY_COMBAT='1')
        ifrit=configs[city+'-ifrit']
        configs[city+'-speeches']=dict(ifrit,OF_QUEST_TRIAL=ifrit['OF_QUEST_TRIAL']+',66047')
        speech=configs[city+'-speeches']
        configs[city+'-companies']=dict(speech,OF_QUEST_TRIAL=speech['OF_QUEST_TRIAL']+',66216,66217,66218',
            OF_QB46='1',OF_QB47='1',OF_QB48='1',OF_E27_GC='1',OF_QUEST_RANGE='1',OF_QUEST_RANGE_FALLBACK='1')
        company=configs[city+'-companies']
        configs[city+'-milkroot']=dict(company,OF_QUEST_TRIAL=company['OF_QUEST_TRIAL']+',66246',
            OF_MILKROOT='1',OF_QUEST_REPORT_TRADE='1',OF_QUEST_EVENT_ENEMIES='1',OF_QUEST_ALLOW_HANDOVER='1',
            OF_QUEST_EOBJ='1',OF_QUEST_EOBJ_SPAWN='1',OF_QUEST_VARS='1',OF_SCENES_NEW='1')
        milkroot=configs[city+'-milkroot']
        configs[city+'-contact']=dict(milkroot,OF_QUEST_TRIAL=milkroot['OF_QUEST_TRIAL']+',66251',
            OF_CONTACT='1',OF_QUEST_EMOTE='1')
        contact=configs[city+'-contact']
        configs[city+'-mushrooms']=dict(contact,OF_QUEST_TRIAL=contact['OF_QUEST_TRIAL']+',69394',OF_MUSHROOMS='1')
        forest=configs[city+'-mushrooms']
        configs[city+'-supply']=dict(forest,OF_QUEST_TRIAL=forest['OF_QUEST_TRIAL']+',66255',OF_SUPPLY='1')
        supply=configs[city+'-supply']
        configs[city+'-claxio']=dict(supply,OF_QUEST_TRIAL=supply['OF_QUEST_TRIAL']+',66260',OF_QB57='1',OF_QB57_NAMES='candidate')
        configs[city+'-tavern']=dict(configs[city+'-claxio'],OF_TAVERN='1')
        configs[city+'-keepsake']=dict(configs[city+'-tavern'],OF_KEEPSAKE='1')
        configs[city+'-wine']=dict(configs[city+'-keepsake'],OF_WINE='1')
        wine=configs[city+'-wine']
        configs[city+'-survey']=dict(wine,OF_SURVEY='1',OF_QUEST_TRIAL=wine['OF_QUEST_TRIAL']+',66274')
        survey=configs[city+'-survey']
        configs[city+'-pursuit']=dict(survey,OF_QB13='1',OF_QUEST_TRIAL=survey['OF_QUEST_TRIAL']+',69398')
        pursuit=configs[city+'-pursuit']
        configs[city+'-toto']=dict(pursuit,OF_DUTY_TOTO_TRIAL='1',OF_QUEST_TRIAL=pursuit['OF_QUEST_TRIAL']+',66050')
        toto=configs[city+'-toto']
        configs[city+'-letter']=dict(toto,OF_SYLPH_LETTER='1',OF_QUEST_TRIAL=toto['OF_QUEST_TRIAL']+',66280,66282',
            OF_QUEST_EMOTE='1',OF_QUEST_RANGE='1',OF_QUEST_EOBJ='1',OF_QUEST_EOBJ_SPAWN='1')
        letter=configs[city+'-letter']
        configs[city+'-beacon']=dict(letter,OF_BEACON='1',OF_QUEST_TRIAL=letter['OF_QUEST_TRIAL']+',66292')
        beacon=configs[city+'-beacon']
        configs[city+'-ambush']=dict(beacon,OF_AMBUSH='1',OF_QUEST_TRIAL=beacon['OF_QUEST_TRIAL']+',66311,66314')
        configs[city+'-wilred']=dict(configs[city+'-ambush'],OF_QB58='1',OF_QB58_NAMES='candidate',OF_QUEST_TRIAL=beacon['OF_QUEST_TRIAL']+',66311,66314,66318')
        configs[city+'-floating']=dict(configs[city+'-wilred'],OF_FLOATING='1',OF_QUEST_TRIAL=configs[city+'-wilred']['OF_QUEST_TRIAL']+',69399,66322,66323')
        configs[city+'-join']=dict(configs[city+'-floating'],OF_DUTY_MANOR_TRIAL='1',OF_QUEST_TRIAL=configs[city+'-floating']['OF_QUEST_TRIAL']+',66335,66336,66337')
    # First unsupported station to probe, including both introductory entries.
    # At the company fork keep every alternative instead of overwriting by position.
    shared_end={'sastasha':28,'tamtara':30,'copperbell':33,'recovery':35,'burial':36,
                'camp':38,'disguise':40,'exchange':40,'ifrit':41,'speeches':42,'companies':41,'milkroot':41,'contact':41,'mushrooms':41,'supply':41,'claxio':41,'tavern':41,'keepsake':41,'wine':41,'survey':41,'pursuit':41,'toto':41,'letter':41,'beacon':41,'ambush':41,'wilred':41,'floating':41,'join':41}
    checked=0
    for profile,extra in configs.items():
        for key in list(os.environ):
            if key.startswith('OF_'): del os.environ[key]
        os.environ.update(base)
        os.environ.update(extra)
        for city,variants in jobs.items():
            if profile.split('-')[0] not in ('default',city):continue
            seq={x['cities'][city]:x['id'] for x in rows if x['cities'].get(city)}
            b=object.__new__(bf.BridgeConn)
            b.L=lambda msg:None
            b.a=SimpleNamespace(territory={'uldah':130,'gridania':132,'limsa':128}[city])
            b.evmirror=ev.QuestMirror()
            plans=b._events_build().plans
            for job,intro in variants.items():
                suffix=profile.split('-',1)[-1]
                if suffix in shared_end:
                    end=shared_end[suffix]+int(city=='uldah')
                else:
                    end=27 if profile=="uldah-envoy" else 25 if profile in ('uldah-stone','uldah-baron','uldah-captain','gridania-forest','limsa-qb29','limsa-light','limsa-ship','limsa-qb24','limsa-qb36','limsa-dinner','limsa-envoy') else 13
                route=[seq[1],intro]+[seq[x] for x in range(3,end)]
                if suffix=='speeches':
                    fork=sorted(x['id'] for x in rows if x['cities'].get(city)==end-1)
                    assert fork==[66216,66217,66218],fork
                    route[-1]=fork[0]
                done=[]
                for qid in route:
                    q=plans.get(qid)
                    mirror=ev.QuestMirror()
                    mirror.apply_sync(dict(active=[],completed=done,attuned=[],level=50,jobId=job))
                    if not ev._available(plans,mirror,qid):
                        reason='unlisted' if not q else ev.unsupported_capabilities(q) or q['requirements']['previous']
                        break
                    done.append(qid)
                else:
                    if suffix in ('milkroot','contact','mushrooms','supply','claxio','tavern','keepsake','wine','survey','pursuit','toto','letter','beacon','ambush','wilred','floating','join'):
                        assert done[-1]==66047
                        for branch in range(66216,66219):
                            completed=done+[branch,branch+3]
                            stations=(66251,69393,69394,66255,66260,66261,69395,69396,69397,66273,66274,69398,66050,66279,66280,66282,66283,66284,66292,66293,66297,66298,66299,66301,66310,66311,66312,66313,66314,66318,66319,69399,69400)
                            end={'milkroot':0,'contact':2,'mushrooms':3,'supply':4,'claxio':6,
                                 'tavern':7,'keepsake':8,'wine':10,'survey':11,'pursuit':12,'toto':14,'letter':18,'beacon':25,'ambush':29,'wilred':31,'floating':33,'join':33}
                            tail=stations[:end[suffix]]
                            for station in (66049,69392,66245,66246)+tail:
                                mirror.apply_sync(dict(active=[],completed=completed,attuned=[],level=50,jobId=job))
                                assert ev._available(plans,mirror,station),(profile,job,branch,station)
                                completed=completed+[station]
                            mirror.apply_sync(dict(active=[],completed=completed,attuned=[],level=50,jobId=job))
                            assert not ev._available(plans,mirror,66246)
                            assert not ev._available(plans,mirror,66251)
                            assert not ev._available(plans,mirror,69393)
                            assert not ev._available(plans,mirror,69394)
                            assert not ev._available(plans,mirror,66255)
                            assert not ev._available(plans,mirror,66260)
                            assert not ev._available(plans,mirror,66261)
                            if suffix=='tavern':
                                assert not ev._available(plans,mirror,69395)
                                assert ev._available(plans,mirror,69396)
                            if suffix=='keepsake':
                                assert not ev._available(plans,mirror,69396)
                                assert ev._available(plans,mirror,69397)
                            if suffix=='wine':
                                assert not ev._available(plans,mirror,69397)
                                assert not ev._available(plans,mirror,66273)
                            if suffix=='survey':
                                assert not ev._available(plans,mirror,66274)
                            if suffix=='pursuit':
                                assert not ev._available(plans,mirror,69398)
                            if suffix=='toto':
                                assert not ev._available(plans,mirror,66050)
                                assert not ev._available(plans,mirror,66279)
                            if suffix=='letter':
                                assert not any(ev._available(plans,mirror,q) for q in (66280,66282,66283,66284))
                            if suffix=='beacon':
                                assert not any(ev._available(plans,mirror,q) for q in tail[-7:])
                            if suffix=='join':
                                for first,other in ((66322,66323),(66323,66322)):
                                    chain=completed+[first]
                                    mirror.apply_sync(dict(active=[],completed=chain,attuned=[],level=50,jobId=job))
                                    assert not ev._available(plans,mirror,66335)
                                    for station in (other,66335,66336,66337,66052):
                                        mirror.apply_sync(dict(active=[],completed=chain,attuned=[],level=50,jobId=job))
                                        assert ev._available(plans,mirror,station),(profile,station)
                                        chain=chain+[station]
                            if suffix=='floating':
                                for first,other in ((66322,66323),(66323,66322)):
                                    mirror.apply_sync(dict(active=[],completed=completed,attuned=[],level=50,jobId=job))
                                    assert ev._available(plans,mirror,first)
                                    mirror.apply_sync(dict(active=[],completed=completed+[first],attuned=[],level=50,jobId=job))
                                    assert not ev._available(plans,mirror,first) and ev._available(plans,mirror,other)
                            if suffix=='wilred':
                                assert not ev._available(plans,mirror,66318)
                            if suffix=='ambush':
                                assert not any(ev._available(plans,mirror,q) for q in tail[-4:])
                        checked+=1
                        continue
                    if suffix=='companies':
                        assert done[-1]==66047
                        def offered(extra):
                            mirror.apply_sync(dict(active=[],completed=done+extra,attuned=[],level=50,jobId=job))
                            return [i for i in range(66216,66222) if ev._available(plans,mirror,i)]
                        assert offered([])==[66216,66217,66218],offered([])
                        for i in range(66216,66219):
                            assert offered([i])==[i+3],offered([i])
                            assert not offered([i,i+3])
                        checked+=1
                        continue
                    assert len(done)==24
                    if profile=='limsa-envoy':
                        assert done[17:]==[65950,66225,66080,66226,66081,66082,66210], done
                    else:
                        assert profile=='gridania-forest' and done[-15:]==[65712,65912,65913,65915,65916,65917,65920,65923,65697,65982,65983,65984,65985,66043,66210]
                    print(profile,city,job,done,'all twenty-two post-intro stations offered')
                    checked+=1
                    continue
                print(profile,city,job,done,'stop',qid,reason)
                if profile=='limsa-acn':
                    mirror.apply_sync(dict(active=[],completed=[65643],attuned=[],level=50,jobId=job))
                    assert [i for i in variants.values() if ev._available(plans,mirror,i)] == [intro]
                want=(1,65645) if profile=='limsa' and job==26 else expected[profile.split('-')[0],city]
                if profile=='uldah-ore':
                    assert done[-2:]==[69388,65843],done
                    want=(8,65856)
                if profile=='uldah-cookie':
                    assert done[-4:]==[65843,65856,66159,65864],done
                    want=(11,66039)
                if profile=='uldah-stone':
                    assert done[-3:]==[66039,65865,65866],done
                    want=(14,69389)
                if profile=='uldah-baron':
                    assert done[-4:]==[69389,65868,65869,65870],done
                    want=(18,65872)
                if suffix=='speeches':
                    assert done[-3:]==[65808,65879,66047],done
                    assert all(not plans.get(i) and not ev._available(plans,mirror,i) for i in fork)
                    want=(41 if city=='uldah' else 40,66216)
                if profile.endswith('-ifrit'):
                    assert done[-3:]==[66110,65808,65879],done
                    want=(40 if city=='uldah' else 39,66047)
                if profile.endswith(('-disguise','-exchange')):
                    assert done[-3:]==[66158,66110,65808],done
                    want=(39 if city=='uldah' else 38,65879)
                if profile.endswith('-camp'):
                    assert done[-4:]==[66155,66156,66157,66158],done
                    want=(37 if city=='uldah' else 36,66110)
                if profile.endswith('-burial'):
                    assert done[-3:]==[66154,66155,66156],done
                    want=(35 if city=='uldah' else 34,66157)
                if profile.endswith('-recovery'):
                    assert done[-4:]==[66045,66046,66154,66155],done
                    want=(34 if city=='uldah' else 33,66156)
                if profile.endswith('-copperbell'):
                    assert done[-7:]==[65781,66212,66213,66214,66196,66045,66046],done
                    want=(32 if city=='uldah' else 31,66154)
                if profile.endswith('-tamtara'):
                    assert done[-4:]==[65781,66212,66213,66214],done
                    want=(29 if city=='uldah' else 28,66196)
                if profile.endswith('-sastasha'):
                    assert done[-3:]==[66209 if city=='uldah' else 66210,65781,66212],done
                    want=(27 if city=='uldah' else 26,66213)
                if profile=='uldah-envoy':
                    assert done[-7:]==[65872,66164,66087,66177,66088,66064,66209],done
                    want=(25,65781)
                if profile=='uldah-captain':
                    assert done[-2:]==[65872,66164],done
                    want=(20,66087)
                if profile=='limsa-rescue':
                    assert done[-3:]==[66002,66003,66004]
                    want=(9,66005)
                if profile=='limsa-dinner':
                    assert done[19:]==[66080,66226,66081], done
                    want=(22,66082)
                if profile=='limsa-qb36':
                    assert done[17:]==[65950,66225,66080,66226], done
                    want=(21,66081)
                if profile=='limsa-qb24':
                    assert done[15:]==[65951,65949,65950,66225], done
                    want=(19,66080)
                if profile=='limsa-qb29':
                    assert done[6:11]==[66002,66003,66004,66005,65933]
                    want=(12,65939)
                if profile in ('limsa-light','limsa-ship'):
                    assert done[11:]==[65938,65939,65942,65948,65951,65949], done
                    want=(17,65950)
                assert (len(done),qid)==want and reason=='unlisted', 'review the city offer checklist'
                checked+=1
    assert checked==276
    print('PASS 276 front-only offer prefixes. Synthetic prerequisites and level 50. No gameplay tested.')

if __name__=='__main__':probe()
