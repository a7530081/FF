"""Apply the FINAL hook lines of the four wire lanes to a COPY of the tree (argv[1] = copy root, argv[2:] = lanes).
Each anchor must occur exactly once (substring count)."""
import sys
P = 'src/Reimagined.OriginalFront/Program.cs'
B = 'work/original-client-run/bridge_front.py'
# (file, mode, anchor, text)   mode: after | before | replace
H = {
 'wire-gold-saucer': [
  (P, 'after', '    private RoomWarpHost? roomWarps;',
   '    private readonly GoldSaucerHost? saucer = GoldSaucerHost.SwitchOn ? new GoldSaucerHost() : null;   // E27 wire-gold-saucer (OF_SAUCER=1, default off; E27/GoldSaucerHost.cs)'),
  (P, 'before', '            case RoomWarpHost.MessageType when roomWarps is not null:',
   '            case GoldSaucerHost.MessageType when saucer is not null: Emit(saucer.Handle(m)); break;   // E27 wire-gold-saucer: triad-talk record / mgp-sync (refusals are results)'),
  (P, 'after', '        TrialMoveChecks.Run(a, dir, Check);',
   '        GoldSaucerChecks.Run(a.ProjectRoot, Check);   // E27 wire-gold-saucer (E27/GoldSaucerHost.cs): replays work/original-client-run/e27_gold_saucer_replay.json; sets and restores OF_SAUCER'),
  (B, 'after', '    rwp = None',
   'try:   # E27 wire-gold-saucer: Triple Triad talk -> rules host (OF_SAUCER=1, default off); every use below tests gsf.on() first\n'
   '    import e27_gold_saucer_front as gsf\n'
   'except ImportError:   # pragma: no cover\n'
   '    gsf = None'),
  (B, 'after', '            rwp.on_client(self, op, p)',
   '        if gsf is not None and op == gsf.C_TALK and gsf.on(): gsf.on_client(self, op, p)   # E27 wire-gold-saucer: log + rules message only; the answer below is unchanged'),
  (B, 'after', "            self.L('RULES %s' % m.get('text')); return",
   "        if t == 'saucer-result' and gsf is not None: gsf.on_host(self, m); return   # E27 wire-gold-saucer: log only (window / MGP display OPEN)"),
 ],
 'wire-housing': [
  (P, 'after', '    private RoomWarpHost? roomWarps;',
   '    private readonly E27.HousingHost? housingHost = E27.HousingHost.FromEnvironment(Console.WriteLine);   // E27 wire-housing (OF_HOUSING=1, default off): E27/HousingHost.cs'),
  (P, 'before', '            case "raise-answer":',
   '            case E27.HousingHost.MessageType when housingHost is not null: housingHost.Handle(m, E27.HousingHost.Served(territories), new RoomWarpPorts(RoomWarpNow, ArriveTravel, RoomWarpInside, Say, Console.WriteLine)); break;   // E27 wire-housing (e27_housing_front.py)'),
  (P, 'after', '        RangeRoomChecks.Run(a, dir, Check);',
   '        E27.HousingChecks.Run(Check);   // E27 wire-housing (E27/HousingHost.cs): sets and restores OF_HOUSING itself'),
  (B, 'before', 'try:   # E26-stations: quest event objects',
   'import e27_housing_front as ehs   # E27 wire-housing (OF_HOUSING=1, default off): ehs.on_client tests the switch itself'),
  (B, 'after', '            rwp.on_client(self, op, p)',
   '        ehs.on_client(self, op, p)   # E27 wire-housing: a housing Warp click -> housing-warp to the rules host; never answers the client'),
 ],
 'wire-mounts-minions': [
  (P, 'replace', 'if (travelHost.Handle(m) is { } travelAnswer)',
   'if (E27MountsMinionsHost.Wrap(runs, Op, m, travelHost.Handle, Say) is { } travelAnswer)   // E27 wire-mounts-minions: same as travelHost.Handle(m) unless OF_E27_MOUNTS_MINIONS=1'),
  (P, 'after', '        TrialMoveChecks.Run(a, dir, Check);',
   '        E27MountsMinionsChecks.Run(a.ProjectRoot, dir, Check);   // E27 wire-mounts-minions: sets and restores its own switch'),
  (B, 'before', 'try:   # E17 flight / dive / pillion',
   'import e27_mounts_minions_front as e27mm   # E27 wire-mounts-minions: inert unless OF_E27_MOUNTS_MINIONS=1 (read per call)'),
  (B, 'before', "        if op == 'water' and meta.get('dive') is not None and ffl is not None:",
   "        if op == 'water' and (e27s := e27mm.water_result_steps(m, self.player, self._travel_actor_ids(), self.__dict__.setdefault('pillion_seats', {}), ffl if ffl is not None and ffl.on('OF_PILLION') else None)): self._tsteps(e27s, e27mm.describe(m))   # E27 wire-mounts-minions"),
 ],
 'wire-repair-materia': [
  (P, 'after', '    private InventoryHost? inventory;',
   '    private E27.RepairMateriaHost? e27Repair;   // E27 wire-repair-materia (OF_REPAIR=1, default off): work/e27/lanes/wire-repair-materia/FINAL/HOOKS.md'),
  (P, 'after', '        inventory = new InventoryHost(runs, Op, Say);',
   '        if (E27.RepairMateriaHost.SwitchOn) e27Repair = new E27.RepairMateriaHost(() => E27.RepairMateriaRunsAdapter.View(runs.GetInventorySnapshot(Op("e27-repair-view"))), Say);'),
  (P, 'before', '            case "inv-sync":',
   '            case E27.RepairMateriaHost.NpcMessage or E27.RepairMateriaHost.RepairMessage or E27.RepairMateriaHost.MeldMessage when e27Repair is not null: if (e27Repair.Handle(m) is { } e27Answer) Emit(e27Answer); break;'),
  (P, 'after', '        TrialMoveChecks.Run(a, dir, Check);',
   '        { var e27rf = E27.RepairMateriaChecks.Run(); Check(e27rf.Count == 0, "E27 repair-materia checks " + (e27rf.Count == 0 ? "OK" : string.Join("; ", e27rf))); }   // E27 wire-repair-materia (E27/RepairMateriaChecks.cs, in-memory writer only)'),
  (B, 'after', '    rwp = None',
   'try:   # E27 wire-repair-materia (OF_REPAIR=1, default off): every use below tests e27rm.on() first\n'
   '    import e27_repair_materia_front as e27rm\n'
   'except ImportError:   # pragma: no cover\n'
   '    e27rm = None'),
  (B, 'before', '        if self.evflow is None and evf is not None and self.in_world and not self.zoning:',
   '        if e27rm is not None and e27rm.on(): e27rm.on_client(self, op, p)   # E27 wire-repair-materia: Talk 766 at a repair NPC -> rules (observe only)'),
  (B, 'before', '    def r_inv_loot(self, m):',
   '    def r_e27_repair_result(self, m): e27rm is not None and e27rm.on_rules(self, m)   # E27 wire-repair-materia: 835 per repaired slot'),
 ],
}

def apply(root, lane):
    for path, mode, anchor, text in H[lane]:
        p = root + '/' + path
        t = open(p, encoding='utf-8', newline='').read()
        nl = '\r\n' if '\r\n' in t else '\n'
        text = text.replace('\n', nl)
        n = t.count(anchor)
        assert n == 1, (lane, path, anchor, n)
        i = t.index(anchor)
        if mode == 'replace':
            t = t[:i] + text + t[i + len(anchor):]
        elif mode == 'before':
            j = t.rfind('\n', 0, i) + 1
            t = t[:j] + text + nl + t[j:]
        else:
            j = t.index('\n', i) + 1
            t = t[:j] + text + nl + t[j:]
        open(p, 'w', encoding='utf-8', newline='').write(t)
    print('hooks applied', lane, len(H[lane]))

if __name__ == '__main__':
    for lane in sys.argv[2:]:
        apply(sys.argv[1], lane)
