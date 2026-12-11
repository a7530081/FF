from pathlib import Path
import json,re,ast,collections
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent;I=R/'work/codex/data-inventory'
scope=json.loads((O/'scope.json').read_text(encoding='utf-8'));baseline=json.loads((I/'scan-findings.json').read_text(encoding='utf-8'))
old={x['path']:x['types'] for x in baseline['findings']};C={x['path'] for x in scope['C']}
pat=re.compile(r'(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])')
contexts=[];file_counts=[]
for p in sorted(C):
 if 'ipv4-shape' not in old.get(p,[]):continue
 obj=json.loads((R/p).read_text(encoding='utf-8-sig'));stack=[(obj,[])];count=0
 while stack:
  node,path=stack.pop()
  if isinstance(node,dict):
   stack.extend((v,path+[k]) for k,v in node.items())
  elif isinstance(node,list):stack.extend((v,path+[i]) for i,v in enumerate(node))
  elif isinstance(node,str) and pat.search(node):
   matches=list(pat.finditer(node));count+=len(matches)
   # A key path and lexical types only. Never retain matched values or surrounding source text.
   contexts.append({'file':p,'json_path':path,'value_type':'string','length':len(node),'matches':len(matches),'entire_string_is_match':bool(pat.fullmatch(node)),'has_uri_syntax':bool(re.search(r'https?://|wss?://|tcp://|udp://',node,re.I)),'has_address_words':bool(re.search(r'\b(?:host|server|address|ipaddr|endpoint|localhost)\b',node,re.I)),'parent_field_names':[x for x in path if isinstance(x,str)][-5:]})
 file_counts.append({'file':p,'matches_in_parsed_values':count})
(O/'c-contexts.json').write_text(json.dumps(contexts,ensure_ascii=False,indent=2),encoding='utf-8');(O/'c-baseline-files.json').write_text(json.dumps(file_counts,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'baseline_ipv4_files':len(file_counts),'context_records':len(contexts),'path_kinds':dict(collections.Counter('/'.join(str(x) if isinstance(x,str) else '*' for x in v['json_path']) for v in contexts)),'uri_contexts':sum(x['has_uri_syntax'] for x in contexts),'address_word_contexts':sum(x['has_address_words'] for x in contexts)},ensure_ascii=False))
