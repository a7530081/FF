# Find an ASCII string in the exe and code that references it via rip-relative lea. usage: strref.py STRING
import sys, os, re, struct, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _lp import *
s = sys.argv[1].encode() + b'\0'
i = data.find(s)
while i != -1:
    if data[i-1] == 0:
        print('string at rva %x' % off2rva(i)); r = off2rva(i)
        print(subprocess.run([sys.executable, '-I', '-B', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ripscan.py'), '%x' % r, '%x' % (r + 1)], capture_output=True, text=True).stdout)
    i = data.find(s, i + 1)
