import sys; sys.path.insert(0, 'D:/Download/remake/work/e19/edits')
from ed import rep
P = 'D:/Download/remake/work/e16/live-batch.ps1'
runs = r"""$runs = @(
  # ---- E19 batch 3: OF_DUTY director chain (work/original-client-run/duty_director.py), measurements 1-8 of work/lane-instance-wire/findings.md
  @{ Id='xdir'; Purpose='E19 OF_DUTY director chain: Sastasha (cfc 4) ACS100 -> CT801 -> 834 -> commence timer; wipe fade; clear banner+WinBGM 18; chest 240/940/926; ACS101 on leave'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141'; Seconds=180; ShotEvery=1; Shots=170; Env=@{ OF_DUTY='1'; OF_DUTY_WIPE_RESTART_S='6'; OF_DUTY_TREASURE_FADE_S='8' }; Accept=$false
     Drive=@('8:auto off', '15:duty start 4', '40:director state', '50:duty wipe', '75:duty clear', '100:duty coffer 1', '125:director treasure player 2 1', '132:director treasure open', '140:director treasure fade', '150:duty leave')
     Grep=@('DIRECTOR begin', 'DIRECTOR send', 'DIRECTOR client CT', 'DIRECTOR commence before', 'DIRECTOR TESTAID', 'DUTY result', 'ZONE change', 'BRIDGE ready') }
  @{ Id='xdir3'; Purpose='E19 clear variant B: 0x40000003 {1} instead of 0x40000002'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141'; Seconds=110; ShotEvery=1; Shots=100; Env=@{ OF_DUTY='1'; OF_DUTY_CLEAR_VARIANT='3' }; Accept=$false
     Drive=@('8:auto off', '15:duty start 4', '45:duty clear', '90:duty leave')
     Grep=@('DIRECTOR begin', 'DIRECTOR send', 'DIRECTOR client CT', 'DUTY result', 'ZONE change') }
  @{ Id='xdirq'; Purpose='E19 measurement 6: ACS100 type 0x8006 (no timer expected) vs 0x8003 test director in 141'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141'; Seconds=90; ShotEvery=1; Shots=85; Env=@{ OF_DUTY='1' }; Accept=$false
     Drive=@('8:auto off', '15:director init 0x80060001 1 0', '25:director commence 60', '38:director terminate', '48:director init 0x80030004 4 0', '58:director commence 60', '72:director terminate')
     Grep=@('DIRECTOR send', 'DIRECTOR client CT', 'DIRECTOR TESTAID') }
"""
rep(P, "$runs = @(\n", runs)
s = open(P, encoding='utf-8', newline='').read()
s = s.replace("'OF_SWITCHTALK_SCENE', 'OF_QUEST_UNSUPPORTED_LOG')", "'OF_SWITCHTALK_SCENE', 'OF_QUEST_UNSUPPORTED_LOG', 'OF_DUTY_WIPE_RESTART_S', 'OF_DUTY_TREASURE_FADE_S', 'OF_DUTY_CLEAR_VARIANT', 'OF_DUTY_TREASURE_KIND', 'OF_DUTY_TREASURE_ITEMS', 'OF_DUTY_TREASURE_AT', 'OF_DUTY_DIRECTOR_CFC')")
open(P, 'w', encoding='utf-8', newline='').write(s)
print(s.count('OF_DUTY_CLEAR_VARIANT'))
