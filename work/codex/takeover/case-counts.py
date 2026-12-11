from pathlib import Path
import json,re
O=Path(__file__).resolve().parent;all_counts={}
for label in ['baseline-ready','01','02','03','04']:
 p=O/(label+'-results.json');rows=json.loads(p.read_text(encoding='utf-8'));counts={}
 for r in rows:
  name=r['name']
  if 'skipped' in r or name.startswith('build-'):continue
  log=O/(label+'-'+name+'.local.log')
  if label=='02' and name=='Quests':log=O/'02-corrected-quests.local.log'
  if label in ['03','04'] and name=='test_event_flow':log=O/(label+'-counter-recheck.local.log')
  if label=='baseline-ready' and name in ['test_e17_flight','test_store_page']:log=O/('baseline-supplement-'+name+'.local.log')
  if not log.is_file():continue
  lines=log.read_text(encoding='utf-8',errors='replace').splitlines();a=sum(x.strip().startswith('PASS ') for x in lines);b=sum(x.strip().startswith('FAIL ') for x in lines)
  r['pass_lines']=a;r['fail_lines']=b
  # A line count is labelled as such; never pretend it is the number of assertions.
  if a and not any(re.search(r'\d+/\d+|\d+ passed|Ran \d+|scenarios',x) for x in r.get('summary',[])):
   r.setdefault('summary',[]).append('PASS行 '+str(a)+'，FAIL行 '+str(b)+'（不是assert數）')
  if name=='capabilities' and not r.get('summary'):r['summary']=lines[-3:]
  counts[name]={'pass_lines':a,'fail_lines':b,'last':lines[-1] if lines else ''}
 p.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8');all_counts[label]=counts
(O/'case-counts.json').write_text(json.dumps(all_counts,ensure_ascii=False,indent=2),encoding='utf-8')
# Baseline supplement records replace two rows in report.py, preserve their explicit count metadata too.
p=O/'baseline-supplement-results.json';sup=json.loads(p.read_text(encoding='utf-8'))
for r in sup:
 c=all_counts['baseline-ready'][r['name']];r.update(pass_lines=c['pass_lines'],fail_lines=c['fail_lines'])
 if r['name']=='test_store_page':r['summary'].append('PASS行 '+str(c['pass_lines'])+'，FAIL行 '+str(c['fail_lines'])+'（不是assert數）')
p.write_text(json.dumps(sup,ensure_ascii=False,indent=2),encoding='utf-8')
p=O/'report.py';s=p.read_text(encoding='utf-8');s=s.replace('(CHECKS|checks:|\\d+/\\d+|passed|failures|ok \\d|Ran \\d)', '(CHECKS|checks:|\\d+/\\d+|passed|failures|PASS行|ok \\d|Ran \\d)');p.write_text(s,encoding='utf-8');print('case counts saved')
