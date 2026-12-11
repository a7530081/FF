"""Build the hook-up diffs of the events lane from the LIVE text (read-only) and write them under work/lane-events/patches/.
Patched copies go to work/lane-events/build/patched/. Every anchor must occur exactly once in the live text (assert).
Run: C:/.../python.exe -B -X utf8 work/lane-events/tools/make_patches.py
Nothing outside work/lane-events is written. The diffs are NOT applied to the live tree."""
import difflib
import hashlib
import os

LANE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
assert LANE.replace('\\', '/').endswith('work/lane-events'), LANE
ROOT = os.path.abspath(os.path.join(LANE, '..', '..'))
import sys
# optional: --base DIR reads the texts from DIR (a copy of the live tree with the items lane patches applied) and writes patches/after-items/
BASE = sys.argv[sys.argv.index('--base') + 1] if '--base' in sys.argv else ROOT
SUB = 'after-items' if '--base' in sys.argv else ''
OUT = os.path.join(LANE, 'patches', SUB)
PATCHED = os.path.join(LANE, 'build', 'patched', SUB)
os.makedirs(OUT, exist_ok=True)
os.makedirs(PATCHED, exist_ok=True)
HASHES = {}


def build(rel, edits):
    raw = open(os.path.join(BASE, rel), 'rb').read()
    HASHES[rel] = hashlib.sha256(raw).hexdigest()
    text = raw.decode('utf-8')
    nl = '\r\n' if '\r\n' in text else '\n'
    new = text
    for old, rep in edits:
        old, rep = old.replace('\n', nl), rep.replace('\n', nl)
        assert new.count(old) == 1, (rel, old[:80], new.count(old))
        new = new.replace(old, rep)
    name = os.path.basename(rel)
    open(os.path.join(PATCHED, name), 'w', encoding='utf-8', newline='').write(new)
    diff = ''.join(difflib.unified_diff(text.splitlines(keepends=True), new.splitlines(keepends=True), 'a/' + rel, 'b/' + rel, n=3))
    open(os.path.join(OUT, name + '.patch'), 'w', encoding='utf-8', newline='').write(diff)
    if name.endswith('.py'):
        compile(new, name, 'exec')
    print(name, 'patched,', sum(1 for l in diff.splitlines() if l.startswith('+') and not l.startswith('+++')), 'lines added')


# ------------------------------------------------------------------------------------------------ bridge_front.py
SPAWN_ALLOC = '''class _SpawnAlloc:
    """events lane: the NPC spawn batch takes spawn indices and entity ids from the same pools as the rules actors (BridgeConn.free / next_id)."""

    def __init__(self, conn):
        self.c = conn

    def take(self):
        c = self.c
        if not c.free:
            return None
        idx = min(c.free); c.free.remove(idx)
        aid = c.next_id; c.next_id += 1
        return idx, aid


'''

EVENT_METHODS = '''    # ---- events lane (work/lane-events/PATCH.md): NPC spawns, Talk/quest/shop/aetheryte flows. Engineering check only; not accepted by the client yet.
    def _events_on(self):
        return evf is not None and self.link is not None and os.environ.get('OF_EVENTS', '1') != '0'

    def _events_start(self):
        """After PlayerSpawn: ask the rules host for the quest log. The answer (r_quest_state) builds the flow, sends 398/503/820 and spawns the NPCs."""
        self.evflow = None
        if self._events_on():
            self.link.send(type='quest-sync')

    def _events_build(self):
        terr = int(self.a.territory)
        path = os.path.join(DATA, 'npcs', '%d.json' % terr)
        if not os.path.exists(path):
            self.L('EVENTS no NPC placement file for territory %d: no NPC spawn, no event flow' % terr)
            return None
        shops = evf.load_shops(os.path.join(DATA, 'items', 'shops.json'))
        flow = evf.EventFlow(evf.NpcTable.load(path), evf.QuestPlans.load(os.path.join(DATA, 'quests', 'playable.json')), self.evmirror, shops,
                             shop_reply=os.environ.get('OF_SHOP_REPLY', 'play'), log=self.L)
        self.L('EVENTS flow for territory %d: %d placed NPCs, %d shops' % (terr, len(flow.table.npcs), len(shops)))
        return flow

    def _events_spawn(self):
        f = self.evflow
        if f is None or os.environ.get('OF_NPC_SPAWN', '1') == '0':
            return
        env = os.environ
        sup = tuple(int(x) for x in env.get('OF_NPC_SUPPRESS_BASE', '').split(',') if x.strip().isdigit())
        left = int(env.get('OF_NPC_BUDGET', '60')) - sum(1 for k, _ in f.table.spawned.values() if k == 'npc')    # the budget caps the NPCs of this connection, not each call
        if left <= 0:
            return
        res = evf.spawn_batch(f.table, self.evmirror, _SpawnAlloc(self), plans=f.plans, budget=left,
                              origin=(self.pos[0], self.pos[2]) if self.pos else None,
                              radius=float(env['OF_NPC_RADIUS']) if env.get('OF_NPC_RADIUS') else None,
                              include_aetherytes=env.get('OF_NPC_AETHERYTE') == '1', include_eobjs=env.get('OF_NPC_EOBJ') == '1',
                              suppress_base=sup, decor=env.get('OF_NPC_DECOR') == '1', enpc_event_id=env.get('OF_ENPC_EVENTID') == '1')
        for (name, op, payload), (kind, aid, n) in zip(res.packets, res.spawned):
            self.c.ipc(name, payload, opcode=op, src=aid)
            self.L('SPAWN %s %r base %s instance %s id %#x' % (kind, n.get('name') or n.get('eobjBaseId') or n.get('aetheryteId'), n.get('enpcBaseId', '-'), n['instanceId'], aid))
        for kind, why, n in res.skipped:
            self.L('SPAWN skipped %s %r: %s' % (kind, n.get('name'), why))

    def _events_apply(self, step):
        for name, op, payload in step.packets:
            self.c.ipc(name, payload, opcode=op)
        for r in step.rules:
            self.link.send(**r)
        for n in step.notes:
            self.L('EVENTS %s' % n)

    def _events_client(self, op, p):
        """Every client packet passes here; EventFlow.on_client returns None for non-event packets."""
        if self.evflow is None or not self.in_world or self.zoning:
            return
        with self.lock:
            try:
                step = self.evflow.on_client(op, p)
            except Exception:
                import traceback
                self.L('EVENTS client packet %d error %s' % (op, traceback.format_exc().replace('\\n', ' | ')))
                return
            if step is not None:
                self._events_apply(step)

    def _events_rules(self, m):
        if self.evflow is None:
            return
        self._events_apply(self.evflow.on_rules(m))
        if m.get('type') in ('quest-result', 'quest-update'):
            self._events_spawn()           # quest-gated NPCs that became visible (NPCs that should vanish are not despawned: gap)
        if m.get('type') == 'quest-result' and m.get('completeFlag') and self.link is not None:
            self.link.send(type='quest-sync')      # experience may have raised the level: refresh the mirror (answer resends 398/503/820)

    def _events_reset(self):
        self.evflow = None                 # zone change: actors are deleted by the caller; the next after_spawn builds a new flow

'''

EVENT_RULES = '''    def r_quest_state(self, m):
        if not self._events_on():
            return
        if self.evmirror is None:
            self.evmirror = evf.QuestMirror()
        self.evmirror.apply_sync(m)
        if self.evflow is None:
            self.evflow = self._events_build()
            if self.evflow is None:
                return
        for name, op, payload in self.evmirror.login_packets():
            self.c.ipc(name, payload, opcode=op)
        self._events_spawn()

    def r_quest_result(self, m):
        self._events_rules(m)

    def r_quest_update(self, m):
        self._events_rules(m)

    def r_shop_result(self, m):
        self._events_rules(m)

    def r_aetheryte_result(self, m):
        self._events_rules(m)

'''

bridge = [
    ("import e5_party_mp as pm\n",
     "import e5_party_mp as pm\ntry:   # events lane (work/lane-events/PATCH.md): NPC spawns and quest/shop/aetheryte event flows; the front runs unchanged without event_flow.py\n"
     "    import event_flow as evf\nexcept ImportError:\n    evf = None\n"),
    ("# ---------------------------------------------------------------------------------------------------------------- per zone connection\nclass BridgeConn(e3.E3):",
     SPAWN_ALLOC + "# ---------------------------------------------------------------------------------------------------------------- per zone connection\nclass BridgeConn(e3.E3):"),
    ("        self.seq0_sent = 0               # E8 item 5: seq-0 player Effects actually sent (counted for the run report)\n",
     "        self.seq0_sent = 0               # E8 item 5: seq-0 player Effects actually sent (counted for the run report)\n"
     "        self.evflow = None; self.evmirror = None      # events lane: EventFlow / QuestMirror of this connection\n"),
    ("            self.link.send(type='sync')      # everything visible is re-sent to this connection\n",
     "            self.link.send(type='sync')      # everything visible is re-sent to this connection\n            self._events_start()             # events lane: quest log, then NPC spawns\n"),
    ("        super().on_client_ipc(op, p)       # load wait, ping reply, POS log (with --e3-move); action decode is overridden below\n",
     "        super().on_client_ipc(op, p)       # load wait, ping reply, POS log (with --e3-move); action decode is overridden below\n        self._events_client(op, p)         # events lane: Talk 766, scene returns/yields, teleport trigger\n"),
    ("                if text in ('recruit', 'disband', 'auto', 'auto on', 'auto off', 'manual', 'engage') or text.startswith('goto '):\n"
     "                    self.link.send(type='command', name=text)\n",
     "                if text in ('recruit', 'disband', 'auto', 'auto on', 'auto off', 'manual', 'engage') or text.startswith('goto '):\n"
     "                    self.link.send(type='command', name=text)\n"
     "                elif text.startswith('questgrant ') and os.environ.get('OF_QUEST_TEST_AID') == '1':     # events lane TEST AID: mark quests completed (no reward)\n"
     "                    self.link.send(type='quest-grant', quests=[int(x) for x in text.split()[1:] if x.isdigit()])\n"),
    ("    def command(self, cmd, why):\n        # control file / script", EVENT_METHODS + "    def command(self, cmd, why):\n        # control file / script"),
    ("    def r_unknown(self, m):\n", EVENT_RULES + "    def r_unknown(self, m):\n"),
    ("            self.qslot = None; self.qwait = []; self.held = []; self.status_lists.clear(); self.status_sent.clear()\n            z = self.c.zs.chara\n",
     "            self.qslot = None; self.qwait = []; self.held = []; self.status_lists.clear(); self.status_sent.clear()\n            self._events_reset()\n            z = self.c.zs.chara\n"),
]
build('work/original-client-run/bridge_front.py', bridge)

# ------------------------------------------------------------------------------------------------ zone_c.py
zone = [
    ("CLIENT_REPLIED = {677, 386, 580, 510, 646, 479}\n",
     "CLIENT_REPLIED = {677, 386, 580, 510, 646, 479}\n"
     "# events lane: Talk 766 and the scene return / yield families are handled by bridge_front._events_client (this set only silences the 'UNHANDLED' log)\n"
     "CLIENT_HANDLED |= {766, 710, 486, 702, 921, 522, 791, 589, 872, 512, 147, 335, 175, 619, 186, 737, 438, 385}\n"),
]
if not SUB:       # zone_c.py is not touched by the items lane's applicable patches; one patch against the live text serves both orders
    build('work/original-client-run/zone_c.py', zone)

# ------------------------------------------------------------------------------------------------ Program.cs
program = [
    ("    private bool playerDown;\n",
     "    private bool playerDown;\n    private QuestHost? questHost;   // events lane: quest log / aetherytes / shops (RunService.Quests.cs), see work/lane-events/PATCH.md\n"),
    ("        runs = new RunService(catalog, Path.Combine(a.StateDir, \"careers.json\"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred);\n",
     "        runs = new RunService(catalog, Path.Combine(a.StateDir, \"careers.json\"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred);\n"
     "        // events lane: quest log, aetherytes and shops. Needs the items lane (rewards and purchases use the TC inventory). OF_NO_QUESTS=1 leaves it out.\n"
     "        var questData = Path.Combine(project, \"data/original-client/quests/playable.json\");\n"
     "        if (Environment.GetEnvironmentVariable(\"OF_NO_QUESTS\") != \"1\" && File.Exists(questData))\n"
     "        {\n"
     "            runs.AttachQuests(QuestCatalog.Load(questData), ShopCatalog.Load(Path.Combine(project, \"data/original-client/items/shops.json\"), Path.Combine(project, \"data/original-client/items/items.json\")));\n"
     "            questHost = new QuestHost(runs, Op, Say);\n"
     "        }\n"),
    ("            case \"command\":\n                RunCommand(((string?)m[\"name\"] ?? \"\").Trim().ToLowerInvariant());\n",
     "            case \"quest-sync\":      // without quest data (files not copied, OF_NO_QUESTS=1) the front still gets an empty log, so it builds its NPC flow\n"
     "                if (questHost is null) Say(\"quests: not attached (data/original-client/quests/playable.json missing or OF_NO_QUESTS=1): empty quest log\");\n"
     "                Emit(questHost is not null ? questHost.Sync() : QuestHost.EmptyState());\n                break;\n"
     "            case \"quest-op\" or \"shop-op\" or \"aetheryte-op\":\n"
     "            case \"quest-grant\" when Environment.GetEnvironmentVariable(\"OF_QUEST_TEST_AID\") == \"1\":   // TEST AID, never part of acceptance play\n"
     "                if ((questHost is not null ? questHost.Handle(m) : QuestHost.NotAttached(m)) is { } questAnswer) Emit(questAnswer);\n                break;\n"
     "            case \"teleport\":\n                Say($\"teleport to aetheryte {(int?)m[\"aetheryte\"]} requested: not wired in the rules host (events lane gap)\");\n                break;\n"
     "            case \"command\":\n                RunCommand(((string?)m[\"name\"] ?? \"\").Trim().ToLowerInvariant());\n"),
    ("        foreach (var e in events) { Translate(e, snap); NoteStatusEvent(e); }\n",
     "        foreach (var e in events) { Translate(e, snap); NoteStatusEvent(e); }\n"
     "        // events lane: kill credit for quest counters (BNpcName of the corpse; the monster still exists in this view, removals come after events)\n"
     "        foreach (var e in events)\n"
     "            if (e.Kind == \"enemy-defeated\" && e.TargetId is { } slainQ && questHost is not null && v.Monsters.FirstOrDefault(x => x.Id == slainQ) is { } corpseQ)\n"
     "                foreach (var questUpdate in questHost.OnEnemyDefeated(corpseQ.BNpcNameId, $\"{slainQ}-{corpseQ.Generation}\")) Emit(questUpdate);\n"),
]
build('src/Reimagined.OriginalFront/Program.cs', program)

open(os.path.join(OUT, 'base-hashes.sha256'), 'w', newline='\n').write(''.join('%s *%s\n' % (h, p) for p, h in HASHES.items()))
print(HASHES)
