p = r'D:\Download\remake\work\e16\live-batch.ps1'
s = open(p, encoding='utf-8-sig').read()
anchor = "  @{ Id='v1';"
new = r"""  @{ Id='v2'; Purpose='mount 1 speed in 141 with TEST AID OF_TEST_503_EXTRA=66260 (MountSpeed quest of 141 marked complete in the 503 packet only) vs v1'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=80; ShotEvery=2; Shots=40; Env=@{ OF_TEST_503_EXTRA='66260' }; Accept=$false
     Drive=@('8:auto off', '12:travel unlock-mount 1', '14:travel mount 1', '22:travel walkto -97.25 10.32 282.56', '34:travel walkto -113.49 17.63 329.06', '46:travel dismount')
     Grep=@('TEST AID OF_TEST_503_EXTRA', 'TRAVEL result mount accepted=True') }
"""
assert s.count(anchor) == 1
s = s.replace(anchor, new + anchor)
for old in ("'OF_PILLION', 'OF_TEST_TERRITORY') { $saved[$k]", "'OF_PILLION', 'OF_TEST_TERRITORY') { [Environment]"):
    assert s.count(old) == 1, old
    s = s.replace(old, old.replace("'OF_TEST_TERRITORY')", "'OF_TEST_TERRITORY', 'OF_TEST_503_EXTRA')"))
open(p, 'w', encoding='utf-8-sig').write(s); print('ok')
