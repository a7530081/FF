import json,glob,os
for f in sorted(glob.glob('data/jobs/rotations/*.json')):
  d=json.load(open(f,encoding='utf-8'))
  print(os.path.basename(f), d.get('job'), [(b['id'],b['levelMin'],b['levelMax']) for b in d.get('brackets',[])], [k for k in d.keys()])
