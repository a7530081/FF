"""Read-only peek into reference .jsonl.gz files (data only, nothing imported or executed from the reference).
Usage: python -I -B cutscene_ref_peek.py <file.jsonl.gz> <mode> [arg]
  head N        first N records (truncated)
  grep TEXT     records whose JSON text contains TEXT (first 20, truncated)
  count TEXT    count of records containing TEXT
"""
import gzip, json, sys

path, mode = sys.argv[1], sys.argv[2]
arg = sys.argv[3] if len(sys.argv) > 3 else ''
width = int(sys.argv[4]) if len(sys.argv) > 4 else 1500
n = 0
with gzip.open(path, 'rt', encoding='utf-8') as f:
    for i, line in enumerate(f):
        if mode == 'head':
            if i >= int(arg):
                break
            print(i, line[:width].rstrip())
        elif mode == 'grep':
            if arg in line:
                n += 1
                if n <= 20:
                    print(i, line[:width].rstrip())
        elif mode == 'count':
            if arg in line:
                n += 1
        elif mode == 'keys':
            if i >= int(arg):
                break
            d = json.loads(line)
            print(i, {k: (type(v).__name__, (len(v) if hasattr(v, '__len__') else v)) for k, v in d.items()})
print('matches' if mode in ('grep', 'count') else 'done', n)
