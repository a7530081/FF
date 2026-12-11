p = 'D:/Download/remake/work/original-client-run/bridge_front.py'
b = open(p, 'rb').read()
b = b.replace(b"ljust(16, b'\x00')", b"ljust(16, bytes(1))")
assert b.count(b'\x00') == 0
open(p, 'wb').write(b)
print('fixed')
