import sys; sys.path.insert(0, 'D:/Download/remake/work/e19/edits')
from ed import rep
BF = 'D:/Download/remake/work/original-client-run/bridge_front.py'
rep(BF, "import gauge_packets as gp\n", "import gauge_packets as gp\nimport gauge_wire as gw    # E19: table-driven ActorGauge 987 for every gauge ClassJob\n")
rep(BF, "        if getattr(self.a, 'bridge_gauge', 1) and self.a.char_class in ELEMENTAL_GAUGE_CLASSES:   # charamake: other classes have no gauge builder yet\n",
        "        if getattr(self.a, 'bridge_gauge', 1):     # E19: an empty gauge for any gauge ClassJob ([] for BLU/DoH/DoL)\n")
s = open(BF, encoding='utf-8', newline='').read()
i = s.index('    def r_gauge(self, m):'); j = s.index('    def r_result(self, m):', i)
nl = '\r\n' if '\r\n' in s else '\n'
new = '''    def r_gauge(self, m):
        """E6/E19: ActorGauge 987 for any gauge ClassJob from the rules 'gauge' message (gauge_wire.encode, table-driven;
        byte0 = the character's ClassJob, compared exactly by the HUD). Timer-only changes are not resent (the client ticks)."""
        if not getattr(self.a, 'bridge_gauge', 1) or not gw.has_gauge(self.a.char_class) or self.__dict__.get('gauge_raw_mute'):
            return
        payload = gw.encode(self.a.char_class, m)
        key = gw.dedupe_key(self.a.char_class, payload)
        if key == getattr(self, 'gauge_key', None):
            return
        self.gauge_key = key
        self.c.ipc(gp.PKT_ACTOR_GAUGE, payload)
        self.L('GAUGE class %d job %s payload %s' % (self.a.char_class, m.get('jobId'), payload.hex()))

'''.replace('\n', nl)
s = s[:i] + new + s[j:]
open(BF, 'w', encoding='utf-8', newline='').write(s)
print('ok')
