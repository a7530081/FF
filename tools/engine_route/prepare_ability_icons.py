"""Bind current ability identities to native Action/Trait icons.

Original game icons borrowed for new V3.1 passives are explicitly labeled.
This prepares a bounded TEX batch; AssetBridge performs mature decoding.
"""
from pathlib import Path
import argparse,json,sys

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',type=Path,required=True);p.add_argument('--tables',type=Path,required=True);a=p.parse_args();project=a.project.resolve()
 sys.path.insert(0,str(project/'tools/job_audit'));from local_excel import read_sheet
 schemas=project/'tools/job_audit/schemas'
 catalogs=[json.loads((project/'data/jobs'/file).read_text(encoding='utf-8-sig')) for file in ('blackmage-v31.json','conjurer-starter.json','marauder-starter.json','archer-starter.json','job-promotions.json')]
 traits=read_sheet(a.tables,'Trait',schemas);actions=read_sheet(a.tables,'Action',schemas)
 abilities={x['id']:x for catalog in catalogs for x in catalog['abilities']}
 borrow={'thm.quick_incantation':'caster.swiftcast','thm.frugal_formula':'caster.lucid_dreaming','thm.frost_prism':'thm.blizzard','blm.ice_shatter':'blm.freeze','blm.storm_conduction':'thm.thunder','blm.astral_focus':'thm.fire','blm.umbral_shelter':'thm.manaward','blm.mobile_weave':'thm.aetherial_manipulation','blm.heart_economy':'blm.umbral_hearts'}
 borrow.update({'cnj.earth_attunement':'cnj.stone','cnj.efficient_cast':'cnj.cure','cnj.quick_prayer':'cnj.cure'})
 borrow.update({'mrd.tempered_edge':'mrd.heavy_swing','mrd.holding_ground':'tank.rampart'})
 borrow['arc.bow_mastery']='arc.heavy_shot'
 output=project/'state/conversion-cache/ui/icons';output.mkdir(parents=True,exist_ok=True);bindings={};requests={}
 for ability in abilities.values():
  source=abilities[borrow.get(ability['id'],ability['id'])]
  if source.get('sourceActionIds'):
   row_id=source['sourceActionIds'][0];icon=actions.rows[row_id]['Icon'];kind='Action'
  elif source.get('sourceTraitIds'):
   row_id=source['sourceTraitIds'][0];icon=traits.rows[row_id]['Icon'];kind='Trait'
  else:raise ValueError('No source icon '+ability['id'])
  native=f'ui/icon/{icon//1000*1000:06d}/{icon:06d}.tex'
  bindings[ability['id']]={'path':str(output/f'{icon:06d}.png'),'sourceIconId':icon,'sourceSheet':kind,'sourceRowId':row_id,'sourceNativePath':native,'bindingKind':'borrowed-original-icon-for-original-design-passive' if ability['id'] in borrow else 'original-source-skill-or-trait','borrowedFromAbilityId':borrow.get(ability['id']),'color':'sRGB native decode without recoloring'}
  requests[native]={'nativePath':native,'filename':f'{icon:06d}.png'}
 decisions={}
 for key,row_id in [('intermission.safe',2876),('intermission.trial',7498)]:
  row=actions.rows[row_id];icon=row['Icon'];native=f'ui/icon/{icon//1000*1000:06d}/{icon:06d}.tex'
  decisions[key]={'path':str(output/f'{icon:06d}.png'),'sourceSheet':'Action','sourceRowId':row_id,'name':row['Name'],'sourceIconId':icon,'sourceNativePath':native,'bindingKind':'borrowed-original-icon-for-intermission'}
  requests[native]={'nativePath':native,'filename':f'{icon:06d}.png'}
 (output/'intermission-icons.json').write_text(json.dumps(decisions,ensure_ascii=False,indent=2),encoding='utf-8')
 (output/'ability-icons.json').write_text(json.dumps(bindings,ensure_ascii=False,indent=2),encoding='utf-8');(output/'requests.json').write_text(json.dumps(list(requests.values()),indent=2),encoding='utf-8')
 print(json.dumps({'abilities':len(bindings),'unique_icons':len(requests),'borrowed':len(borrow),'output':str(output)}))

if __name__=='__main__':main()
