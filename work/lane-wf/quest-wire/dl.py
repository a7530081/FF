# dl.py <rva> <len>: linear dump
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _x import *
r = int(sys.argv[1], 16); n = int(sys.argv[2], 16)
t = dfunc(r, n); sv('%x_lin.asm' % r, t); print(t)
