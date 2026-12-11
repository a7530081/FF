# E13: keep the display on for N seconds (SetThreadExecutionState ES_CONTINUOUS|ES_DISPLAY_REQUIRED|ES_SYSTEM_REQUIRED) so PrintWindow
# captures are not black while the monitor is in idle power-off. No input, no settings change; released when this process exits.
import ctypes, sys, time
k = ctypes.WinDLL('kernel32')
k.SetThreadExecutionState(0x80000000 | 0x00000002 | 0x00000001)
time.sleep(float(sys.argv[1]) if len(sys.argv) > 1 else 300)
k.SetThreadExecutionState(0x80000000)
