import io
p='work/e16/live-batch.ps1'
s=io.open(p,encoding='utf-8-sig').read()
anchor="  @{ Id='s152b';"
add=("  @{ Id='s152c'; Purpose='E18: s152a (OF_PREPULL=0) with a 480 s window: the 116.6 s fight of e18-s152a ran into the end of its 300 s window'; Src='state\original-client-runs\e14-s152'; Chara=''\n"
"     BridgeArgs='--territory 152 --start-near-instance 3729746 --test-career-level 44 --roam'; Seconds=480; ShotEvery=4; Shots=120\n"
"     Env=@{ OF_FIELD_NONCE='e8seed2'; OF_PREPULL='0' }; Accept=$true; Drive=@('20:recruit'); Grep=@('chain-none', 'prepull-start', 'roam-start', 'COMPANION unavailable', 'COMPANION companion', 'SPAWN ally') }\n")
assert "Id='s152c'" not in s and s.count(anchor)==1
s=s.replace(anchor, add+anchor)
io.open(p,'w',encoding='utf-8-sig').write(s)
print('ok')
