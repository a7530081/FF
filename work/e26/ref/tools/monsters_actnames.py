import sys, gzip, json
ref = sys.argv[1]; want = {7, 870, 871, 872, 873, 390, 971, 31, 9, 97, 101, 588, 351, 966, 329, 378, 387, 907, 541, 544, 556, 834, 722, 1000, 555, 835}
first = True
for line in gzip.open(ref + '/modules/jobs/data/actions.jsonl.gz', 'rt', encoding='utf-8'):
    r = json.loads(line)
    if first: print(sorted(r.keys())); first = False
    i = r.get('action_id', r.get('id'))
    if i in want: print(json.dumps(r, ensure_ascii=False)[:700])
