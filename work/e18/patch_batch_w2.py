p = r'D:\Download\remake\work\e16\live-batch.ps1'
s = open(p, encoding='utf-8-sig').read()
old = r"""     Src='state\original-client-runs\e15-p1'; Lobby='state\original-client-runs\e12-l1'; Chara=''; BridgeArgs='--territory 141'; Seconds=130"""
new = r"""     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=130"""
assert s.count(old) == 1; s = s.replace(old, new)
s = s.replace("refused 2nd 衝刺 (recast), mount 1; HUD world (lobby record worldId 63)'", "refused 2nd 衝刺 (recast), mount 1; HUD world (lobby default)'")
old2 = "  @{ Id='v1';"
new2 = r"""  @{ Id='w2'; Purpose='login of slot 0 of the same 5-record lobby file (worldId 63 saved): HUD top-right world must read 巴哈姆特'
     Src='state\original-client-runs\e12-l1'; Lobby='state\original-client-runs\e12-l1'; Chara=''; BridgeArgs='--territory 130'
     Seconds=60; ShotEvery=2; Shots=30; Env=@{}; Accept=$false; Drive=@('8:auto off'); Grep=@('CHARA SELECT', 'chara entry slot') }
  @{ Id='v1';"""
assert s.count(old2) == 1; s = s.replace(old2, new2)
open(p, 'w', encoding='utf-8-sig').write(s)
print('ok')
