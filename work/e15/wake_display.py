# E16: NEUTERED. This script used to broadcast WM_SYSCOMMAND SC_MONITORPOWER (power on) and, with argv 'nudge', send one zero-distance
# synthetic mouse move (MOUSEEVENTF_MOVE 0,0) to the whole desktop. E15 ran the nudge once at 02:34:58 (docs/original-client-play.md E15
# section 0 and 7): that broke the rule "input only inside the game window I started" and was followed by the display output switching to
# the virtual "WinDisc 1280x720" and four DirectX 10000000 launches (INFERRED cause). Both paths are removed: no input, no display power
# messages, no execution-state requests. The launchers now refuse to start without a physical display instead
# (work/original-client-run/display_check.ps1, read-only). Turning the TV/monitor on is the owner's job.
import sys

print('wake_display.py is disabled (E16): it never wakes the display or sends input. Turn the TV/monitor on by hand; '
      'Play-Original.ps1 / run_e3.ps1 refuse to start without a physical display.', file=sys.stderr)
sys.exit(1)
