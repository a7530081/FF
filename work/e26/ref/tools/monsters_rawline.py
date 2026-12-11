# print given 1-based line numbers of one member of the reference tar.xz (stream, read-only; ids of players masked)
import sys, tarfile, re
tar, want = sys.argv[1], sys.argv[2]; nums = {int(x) for x in sys.argv[3:]}
with tarfile.open(tar, mode='r|xz') as tf:
    for m in tf:
        if m.isfile() and want in m.name:
            for i, b in enumerate(tf.extractfile(m), 1):
                if i in nums: print(i, re.sub(r'\|10[0-9A-F]{6}\|[^|]*', '|10xxxxxx|<player>', b.decode('utf-8', 'replace').rstrip())[:260])
                if i > max(nums): break
            break
