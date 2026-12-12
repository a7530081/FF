# Spec: test aid `travel refusezone` (force a refused or unanswered zone line, one-step live check of OF_ZONELINE_RESCUE)

Status: SPEC + proposed diff only. Nothing in the tree was edited, nothing run, no game or server started. Labels: MEASURED (file:line, read this session) / INFERRED / OPEN.
Line numbers are of `work/original-client-run/bridge_front.py` and `test_opening_enter.py` as read on 2026-12-12 (other agents are editing; apply by context, not by line).

## 1. Why this is needed

- MEASURED bridge_front.py:725-733: a client 527 (C_ZONEJUMP) is decoded; with `OF_ZONELINE_RESCUE=1` `_zoneline_arm(zj)` arms a timer (`OF_ZONELINE_RESCUE_S`, default 3 s) and records `zj_pending`; then the exit id is forwarded to the rules (`link.send(type='zonejump')`).
- MEASURED bridge_front.py:1516-1519: a rules `travel-result op='zone-line' accepted=False` with `zj_pending` set calls `_zoneline_rescue('refused: ...')` at once. Without any answer the timer calls `_zoneline_rescue('no answer after N s')` (4420).
- MEASURED 4447-4479: rescue = `rezone` (default: PrepareZoning + InitZone + PlayerSpawn at the pull-back point, facing reversed) or `release` (792 release + ActorSetPos + ACS 203 code 4, escalating to rezone after 3 s without UpdatePosition). Loop guard: more than `ZONELINE_RESCUE_LIMIT` (3) rescues in a row for one exit -> stop line.
- Today the rescue can only be exercised live when the real rules host refuses or ignores a real exit. The only refusal known is the opening one (test_opening_enter.py:400 uses reason 'opening: zone-line refused'). The owner cannot make a normal exit fail on demand, so the black-screen rescue (client stays in BetweenAreas, docs/original-client-travel-packets.md:44 per bridge_front.py:1518) has no repeatable live trigger. OPEN: whether the client really shows black screen and recovers after rezone/release is a live fact; the unit tests (test_opening_enter.py section 5) only prove the front's behaviour.

## 2. Verb

Control file line (same lane as `travel openmode` / `travel rezone`; handled in `_travel_test`, which needs neither the travel lane nor the rules link, bridge_front.py:1636-1637):

```
travel refusezone <silent|refuse|off> [count]
```

| arg | meaning |
|---|---|
| `silent` | the next `count` client 527 packets are NOT forwarded to the rules: no zone change, no refusal, nothing sent to the client. Rescue must come from the timer (`no answer after N s`). |
| `refuse` | same non-forwarding, plus after 0.1 s the front feeds its own result handler `r_travel_result(dict(type='travel-result', op='zone-line', accepted=False, reason='TESTAID refusezone', ctx=None))`, the exact message shape the production refusal path and the existing unit tests use. Rescue comes from the refusal branch (`refused: TESTAID refusezone`). |
| `off` | clear. |
| `count` | integer >= 1, default 1 ("the next 527"). `4` with `refuse` exercises the loop guard (3 rescues then the stop line). |

State: `self.zj_refuse = (mode, left)`, created only by this verb, popped when `left` reaches 0 or on `off`. With the verb unused no attribute and no log line exists, so the existing identity checks (`not any(k.startswith('zj_') ...)`, test_opening_enter.py:330, 475) stay valid.

Design decisions:
- Skip forwarding to the rules (rather than forwarding and swallowing the rules' zone change): the rules host's territory stays unchanged, so the later rescue rezone (which by design does not tell the rules, bridge_front.py:4496-4498) leaves both sides consistent, and no rules-side change is needed (no .NET build).
- `refuse` is asynchronous (0.1 s daemon Timer) to mimic the link-thread arrival of a real answer and to avoid running a PrepareZoning burst inside the packet handler. INFERRED: real refusals arrive from the link thread; the exact delay is irrelevant.
- If `OF_ZONELINE_RESCUE` is not `1` the verb still works but logs `WARNING rescue switch off: nothing will rescue` - this is the useful baseline (reproduces the stuck client) and is labelled as such.
- One-shot per verb use; TESTAID only (control file), never acceptance play, labelled in logs `ZONELINE TESTAID`.

Log lines (grep targets for the live run):

```
TRAVEL TESTAID refusezone <mode> x<count> armed (OF_ZONELINE_RESCUE=<1|off>, S=<secs>)
ZONELINE TESTAID refusezone silent: 527 exit <id> not forwarded to the rules (<n> left)
ZONELINE TESTAID refusezone refuse: 527 exit <id> not forwarded; refusal in 0.1 s (<n> left)
ZONELINE armed exit <id> ...                      (existing, from the real 527 path)
ZONELINE rescue rezone exit <id>: no answer after 3.0 s | refused: TESTAID refusezone   (existing)
REZONE same territory <t> at (...) ... ; ZONE change -> <t> at (...)                     (existing)
```

## 3. Proposed diff

Four edits to `bridge_front.py` (dispatch tuple, `_travel_test` branch, `on_client_ipc` hook, two helper methods next to `_zoneline_rezone`) plus tests added to `test_opening_enter.py` (one existing assertion changes because it pins the exact `if zj and self.link:` text).

```diff
--- a/work/original-client-run/bridge_front.py
+++ b/work/original-client-run/bridge_front.py
@@ command(): travel verbs handled by the front (line ~1094)
-        if cmd.split()[0] == 'travel' and len(cmd.split()) >= 2 and cmd.split()[1] in ('teleport', 'mount', ..., 'evopen', 'openmode', 'rezone'):
+        if cmd.split()[0] == 'travel' and len(cmd.split()) >= 2 and cmd.split()[1] in ('teleport', 'mount', ..., 'evopen', 'openmode', 'rezone', 'refusezone'):
             return self._travel_test(cmd)
@@ _travel_test docstring (line ~1633), add after the `travel rezone` line
           travel rezone                 E26-enter TEST AID: same-territory reload (PrepareZoning + InitZone + PlayerSpawn) at the current point
+          travel refusezone <silent|refuse|off> [count]   E26-enter TEST AID: the next [count] client 527 get no zone change: silent = no answer,
+                                        refuse = the front's own refused zone-line result (needs OF_ZONELINE_RESCUE=1 to be rescued)
@@ _travel_test (line ~1636)
-        if w[1] in ('openmode', 'rezone'):
+        if w[1] in ('openmode', 'rezone', 'refusezone'):
             # E26-enter TEST AIDs (control file only, never acceptance play): need neither the travel lane nor the rules link
-            if w[1] == 'openmode':
+            if w[1] == 'refusezone':
+                self._zoneline_refuse_set(w, cmd)
+            elif w[1] == 'openmode':
                 if evf is None:
@@ on_client_ipc, 527 branch (line ~727-733)
             if zj and zoneline_rescue_on():
                 self._zoneline_arm(zj)         # E26-enter F3: rescue if no zone change follows
-            if zj and self.link:
+            if zj and self._zoneline_refuse_take(zj):
+                pass                           # E26-enter TEST AID `travel refusezone`: the rules never see this 527
+            elif zj and self.link:
                 self.link.send(type='zonejump', exitId=zj[0])
@@ after _zoneline_rezone (line ~4493)
     def _zoneline_rezone(self, exit_id, p, why):
         self._rezone_here('zone-line rescue exit %d: %s' % (exit_id, why), pos=p, turn=True)
 
+    ZONELINE_REFUSE_MODES = ('silent', 'refuse', 'off')
+
+    def _zoneline_refuse_set(self, w, cmd):
+        """TEST AID `travel refusezone <silent|refuse|off> [count]` (control file only)."""
+        if len(w) not in (3, 4) or w[2] not in self.ZONELINE_REFUSE_MODES:
+            self.L('TRAVEL TESTAID refusezone usage: travel refusezone <%s> [count] (got %r); unchanged %s' % (
+                '|'.join(self.ZONELINE_REFUSE_MODES), cmd, self.__dict__.get('zj_refuse')))
+            return
+        try:
+            left = int(w[3]) if len(w) == 4 else 1
+        except ValueError:
+            left = 0
+        if w[2] != 'off' and left < 1:
+            self.L('TRAVEL TESTAID refusezone usage: count must be an integer >= 1 (got %r); unchanged %s' % (cmd, self.__dict__.get('zj_refuse')))
+            return
+        with self.lock:
+            if w[2] == 'off':
+                self.__dict__.pop('zj_refuse', None)
+                self.L('TRAVEL TESTAID refusezone off')
+                return
+            self.zj_refuse = (w[2], left)
+        self.L('TRAVEL TESTAID refusezone %s x%d armed (OF_ZONELINE_RESCUE=%s, S=%s)%s' % (
+            w[2], left, '1' if zoneline_rescue_on() else 'off', os.environ.get('OF_ZONELINE_RESCUE_S', '3'),
+            '' if zoneline_rescue_on() else ' WARNING rescue switch off: nothing will rescue the client (baseline stuck-client check)'))
+
+    def _zoneline_refuse_take(self, zj):
+        """True = this 527 is swallowed (not forwarded to the rules). Runs after _zoneline_arm, so zj_pending/timer already exist when
+        the rescue switch is on. Creates no state and logs nothing unless `travel refusezone` was used."""
+        with self.lock:
+            st = self.__dict__.get('zj_refuse')
+            if not st:
+                return False
+            mode, left = st
+            left -= 1
+            if left <= 0:
+                self.__dict__.pop('zj_refuse', None)
+            else:
+                self.zj_refuse = (mode, left)
+        if mode == 'refuse':
+            self.L('ZONELINE TESTAID refusezone refuse: 527 exit %d not forwarded; refusal in 0.1 s (%d left)' % (zj[0], left))
+            tm = threading.Timer(0.1, self.r_travel_result, args=(dict(type='travel-result', op='zone-line', accepted=False,
+                                                                        reason='TESTAID refusezone', ctx=None),))
+            tm.daemon = True; tm.start()
+        else:
+            self.L('ZONELINE TESTAID refusezone silent: 527 exit %d not forwarded to the rules (%d left)' % (zj[0], left))
+        return True
+
--- a/work/original-client-run/test_opening_enter.py
+++ b/work/original-client-run/test_opening_enter.py
@@ line 354 (the pinned hook text now has `elif`)
-      and "            if zj and self.link:\n                self.link.send(type='zonejump', exitId=zj[0])" in bsrc)
+      and "            elif zj and self.link:\n                self.link.send(type='zonejump', exitId=zj[0])" in bsrc)
@@ before the final print('E26 ENTER CHECKS ...') (after the OF_OPENING_SEQ check)
+# ============================================================================================== 5b. travel refusezone TEST AID
+clear()
+check('refusezone: verb is in the front dispatch tuple and the usage rejects bad input without state',
+      "'openmode', 'rezone', 'refusezone')" in bsrc and not any(k.startswith('zj_') for k in bridge(130).__dict__))
+b = bridge(130)
+for bad in ('travel refusezone', 'travel refusezone maybe', 'travel refusezone silent x', 'travel refusezone refuse 0'):
+    b._travel_test(bad)
+check('refusezone: bad forms log usage and set nothing', sum('refusezone usage' in x for x in b.logs) == 4 and 'zj_refuse' not in b.__dict__, b.logs)
+b._travel_test('travel refusezone silent'); b._travel_test('travel refusezone off')
+check('refusezone off clears', 'zj_refuse' not in b.__dict__ and any(x == 'TRAVEL TESTAID refusezone off' for x in b.logs))
+# --- silent: no forward, timer rescue (rescue switch on)
+os.environ['OF_ZONELINE_RESCUE'] = '1'; os.environ['OF_ZONELINE_RESCUE_S'] = '0.2'
+kb = kit.bridge(130)
+kb._travel_test('travel refusezone silent')
+kb.on_client_ipc(bf.C_ZONEJUMP, Z527)
+check('refusezone silent: the 527 is logged, armed, NOT forwarded to the rules; the aid is one-shot',
+      not [m for m in kb.link.msgs if m.get('type') == 'zonejump'] and kb.zj_pending[1] == EXIT and 'zj_refuse' not in kb.__dict__
+      and any('refusezone silent: 527 exit %d not forwarded' % EXIT in x for x in kb.logs), kb.logs)
+kb._zoneline_cancel('test end')
+kb.on_client_ipc(bf.C_ZONEJUMP, Z527)
+check('refusezone: the next 527 after the one-shot is forwarded normally',
+      [m for m in kb.link.msgs if m.get('type') == 'zonejump'] == [dict(type='zonejump', exitId=EXIT)])
+kb._zoneline_cancel('test end')
+b = bridge(130); walk(b)
+b._travel_test('travel refusezone silent')
+b._zoneline_arm((EXIT, P_EXIT)); b._zoneline_refuse_take((EXIT, P_EXIT))     # the two calls on_client_ipc makes for a 527
+ok = wait_for(lambda: any(x.startswith('ZONELINE rescue rezone exit %d: no answer after 0.2 s' % EXIT) for x in b.logs))
+check('refusezone silent: no answer -> timer rescue rezone (PrepareZoning + InitZone), no refusal log',
+      ok and names(b).count('PrepareZoning') == 1 and not any('refused:' in x for x in b.logs), b.logs)
+# --- refuse: refusal path, not the timer
+os.environ['OF_ZONELINE_RESCUE_S'] = '30'
+b = bridge(130); walk(b)
+b._travel_test('travel refusezone refuse')
+b._zoneline_arm((EXIT, P_EXIT)); b._zoneline_refuse_take((EXIT, P_EXIT))
+ok = wait_for(lambda: any(x.startswith('ZONELINE rescue rezone exit %d: refused: TESTAID refusezone' % EXIT) for x in b.logs))
+check('refusezone refuse: the front-fed refused zone-line result rescues at once (no 30 s wait), exactly one reload, timer cancelled by the zone change',
+      ok and names(b).count('PrepareZoning') == 1 and b.__dict__.get('zj_timer') is None and b.__dict__.get('zj_pending') is None, b.logs)
+# --- count 4 + refuse: loop guard (3 rescues, then the stop line)
+b = bridge(130); walk(b)
+b._travel_test('travel refusezone refuse 4')
+for i in range(4):
+    b._zoneline_arm((EXIT, P_EXIT)); b._zoneline_refuse_take((EXIT, P_EXIT))
+    wait_for(lambda: sum(x.startswith('ZONELINE rescue ') for x in b.logs) >= i + 1, 2.0)
+    b.zoning = False; b.in_world = True      # what after_spawn does on the client's FinishLoading
+check('refusezone refuse x4: the loop guard stops at %d rescues and logs the stop line' % bf.BridgeConn.ZONELINE_RESCUE_LIMIT,
+      names(b).count('PrepareZoning') == bf.BridgeConn.ZONELINE_RESCUE_LIMIT and sum(x.startswith('ZONELINE rescue stopped exit %d' % EXIT) for x in b.logs) == 1
+      and 'zj_refuse' not in b.__dict__, b.logs)
+# --- rescue switch off: the aid still works as the stuck-client baseline, with a warning, and nothing rescues
+clear()
+b = bridge(130)
+b._travel_test('travel refusezone refuse')
+check('refusezone with OF_ZONELINE_RESCUE unset: armed with a WARNING; the 527 is swallowed; no timer, no rescue, no reload',
+      any('WARNING rescue switch off' in x for x in b.logs) and b._zoneline_refuse_take((EXIT, P_EXIT)) and not b.__dict__.get('zj_timer')
+      and not any(x.startswith('ZONELINE rescue') for x in b.logs) and 'PrepareZoning' not in names(b))
+clear()
```

Notes on the tests (INFERRED, not run): `kit`, `Z527`, `walk`, `wait_for`, `EXIT`, `P_EXIT`, `bsrc` already exist at module level of test_opening_enter.py (lines 333-350, 464-465), so section 5b must be appended after them (it is, at the end). In the "refuse" test the Timer callback calls `r_travel_result` with `ctx=None` as at test_opening_enter.py:400; the later `wait_for` needs the rescue's `zone_change` to finish, which the existing refusal test already shows is synchronous. The last check calls `_zoneline_refuse_take` while the rescue switch is off, which arms nothing and starts a refusal Timer whose `r_travel_result` takes the non-rescue branch (line 1516 needs `zj_pending` and the switch): a harmless extra `TRAVEL result` log. If it proves flaky, call it with mode `silent` instead.

Reuse note: `zoneline_rescue_on()` is a module function (bridge_front.py:301-303), usable from the method as written.

## 4. Owner's live steps (one cycle, about 2 minutes)

Preconditions (INFERRED from the rest of the setup; adjust to your usual launcher): the front is started with the same environment as your normal run plus `OF_ZONELINE_RESCUE=1`. Optionally `OF_ZONELINE_RESCUE_S=3` (default) and `OF_ZONELINE_RESCUE_MODE=rezone` (default). You stand in a zone that has a normal exit box you can walk into. A character whose normal exits are walkable is needed; the opening territory 182 exit also works.

1. Baseline (optional, shows the problem): put `travel refusezone silent` in the control file WITHOUT `OF_ZONELINE_RESCUE=1` in the environment. Log shows `WARNING rescue switch off`. Walk into the exit. Expected if the black screen is real: client stays in the zoning/black state and never recovers. Restart the front afterwards.
2. Silent variant (timer rescue): start with `OF_ZONELINE_RESCUE=1`. Control file: `travel refusezone silent`. Walk into any exit box.
   - Log must show, in order: `ZONEJUMP (...)`, `ZONELINE armed exit N ...`, `ZONELINE TESTAID refusezone silent: 527 exit N not forwarded ...`, then about 3 s later `ZONELINE rescue rezone exit N: no answer after 3.0 s (pull-back ..., ...)`, `REZONE same territory ...`, `ZONE change -> <same territory> at (...)`.
   - On screen to judge (human observation, not log): black screen appears and then you are back, standing at a point away from the exit, facing away; controls work; map and companions as before.
3. Refuse variant: control file `travel refusezone refuse`. Walk into the exit again.
   - Log: `ZONELINE TESTAID refusezone refuse: 527 exit N not forwarded; refusal in 0.1 s`, `TRAVEL result zone-line accepted=False reason=TESTAID refusezone`, `ZONELINE rescue rezone exit N: refused: TESTAID refusezone`, `REZONE ...`. The reload should come well under 3 s after the 527.
4. Control: `travel refusezone off` (or just walk again; the aid is one-shot). The same exit now zones normally to the next area. Confirms the rescue did not damage the real path.
5. Optional loop guard: `travel refusezone refuse 4`, walk into the exit four times (each rescue puts you back before the box). The 4th gives `ZONELINE rescue stopped exit N ... limit 3`; use `travel rezone` by hand to recover.
6. Optional release mode: restart with `OF_ZONELINE_RESCUE_MODE=release` and repeat step 3. Expected log `ZONELINE rescue release`, then either `UpdatePosition resumed, no escalation` or, after 3 s, `escalated`. OPEN: whether the 792 release alone clears the client's black screen is exactly what this step measures.

Record in work/e26/live/ (a new live note) which of steps 1-6 produced which on-screen result. A pass of step 2 and 3 on screen is the first actual client evidence for the rescue; unit tests alone prove only the front's packets.

## 5. Not covered / OPEN

- Whether a client that really gets no answer behaves like the simulated silent case is only known if step 1 shows the stuck state (otherwise the black screen premise itself is unverified).
- The aid does not alter what the rules host does for refusals (e.g. the opening-refusal reason string); `reason='TESTAID refusezone'` is distinct on purpose so logs are unambiguous.
- Combined rules+front tests were not planned (no .NET build allowed); the .NET side is untouched.
