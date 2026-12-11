import sys, gzip, json, re
ref = sys.argv[1]; pat = re.compile(sys.argv[2], re.I); n = 0
for line in gzip.open(ref + '/evidence/FILE_INDEX.jsonl.gz', 'rt', encoding='utf-8'):
    if n == 0: print(line[:500]); 
    n += 1
    if pat.search(line): print(line[:420].rstrip())
print('rows', n)
