def sub(path, pairs):
    t=open(path,encoding='utf-8',newline='').read()
    crlf='\r\n' in t
    for a,b in pairs:
        if crlf: a=a.replace('\n','\r\n'); b=b.replace('\n','\r\n')
        assert t.count(a)==1,(path,a[:50],t.count(a))
        t=t.replace(a,b)
    open(path,'w',encoding='utf-8',newline='').write(t)
ef='work/original-client-run/event_flow.py'
sub(ef,[
("SCENE_RETURN_WAIT_S = 150.0\n",
"SCENE_RETURN_WAIT_S = 150.0     # E26: watchdog note only (a cutscene can be longer); the event stays open\n"
"# E26 review fix: EventFinish during a playing cutscene left the screen black (E24), so the hard limit is far above any 2.0 cutscene\n"
"# and applies to cutscene scenes only. OF_QUEST_CUTSCENE_TIMEOUT_S=0 disables the hard limit (watchdog note only). implementation_choice.\n"
"CUTSCENE_HARD_LIMIT_S = float(os.environ.get('OF_QUEST_CUTSCENE_TIMEOUT_S', '1800'))\n"),
("        return any(s.waiting == 'return' and s.ctx.get('run') is not None for s in self.open.values())\n",
"        return any(s.waiting == 'return' and self._cur_is_cutscene(s) for s in self.open.values())\n\n"
"    @staticmethod\n"
"    def _cur_is_cutscene(s):\n"
"        run = s.ctx.get('run')\n"
"        return bool(run is not None and not run.done and run.cur is not None and run.by_scene[run.cur].get('isCutscene'))\n"),
("            if s.waiting == 'return' and s.ctx.get('run') is not None and now - getattr(s, 'return_since', now) > SCENE_RETURN_WAIT_S:\n"
"                step.notes.append('scene-return-timeout handler %#x after %.1f s (OPEN timeout policy)' % (s.handler, SCENE_RETURN_WAIT_S))\n"
"                self._finish(s, step, result=0)\n",
"            if s.waiting == 'return' and self._cur_is_cutscene(s) and now - getattr(s, 'return_since', now) > SCENE_RETURN_WAIT_S:\n"
"                waited = now - getattr(s, 'return_since', now)\n"
"                if CUTSCENE_HARD_LIMIT_S > 0 and waited > CUTSCENE_HARD_LIMIT_S:\n"
"                    step.notes.append('scene-return-timeout handler %#x after %.1f s (hard limit, OPEN timeout policy)' % (s.handler, waited))\n"
"                    self._finish(s, step, result=0)\n"
"                elif not getattr(s, 'return_watchdog_noted', False):\n"
"                    s.return_watchdog_noted = True\n"
"                    step.notes.append('scene watchdog: cutscene handler %#x still open after %.1f s (no EventReturn yet); event kept open' % (s.handler, waited))\n"),
("    if unsupported_capabilities(q):\n        return False\n    prev = q['requirements']['previous']",
"    if unsupported_capabilities(q):\n        return False\n"
"    # E26 review fix: the cutscene flags, world hold and watchdog exist only on the SceneRun path (OF_SCENES_NEW=1)\n"
"    if 'cutscene' in (q.get('capabilities') or []) and docs is None:\n        return False\n"
"    prev = q['requirements']['previous']"),
])
bf='work/original-client-run/bridge_front.py'
sub(bf,[
("        self.evflow = None\n        if self._events_on():\n            self.link.send(type='quest-sync')\n",
"        self.evflow = None\n"
"        # E26 review fix: a connection that ended mid-cutscene leaves the rules host paused (InScene); always clear it on a fresh spawn\n"
"        if self.link is not None and not self.__dict__.get('duty_intro'):\n"
"            self.scene_hold = False; self.quest_scene_hold = False\n"
"            self.link.send(type='command', name='scene off')\n"
"        if self._events_on():\n            self.link.send(type='quest-sync')\n"),
("        self._weather_cancel('disconnect')       # E19\n        if self.link and self.link.conn is self:\n",
"        self._weather_cancel('disconnect')       # E19\n"
"        if self.link and self.link.conn is self and self.__dict__.get('scene_hold'):\n"
"            self._scene_hold(False, 'disconnect')     # E26 review fix: never leave the world paused\n"
"        if self.link and self.link.conn is self:\n"),
("            tm = threading.Timer(evf.SCENE_RETURN_WAIT_S + 0.5, self._events_expire); tm.daemon = True; tm.start()\n",
"            tm = threading.Timer(evf.SCENE_RETURN_WAIT_S + 0.5, self._events_expire); tm.daemon = True; tm.start()\n"
"            if evf.CUTSCENE_HARD_LIMIT_S > evf.SCENE_RETURN_WAIT_S:\n"
"                tm = threading.Timer(evf.CUTSCENE_HARD_LIMIT_S + 0.5, self._events_expire); tm.daemon = True; tm.start()\n"),
])
qs='src/Reimagined.Server/FieldWorld.QuestSpawns.cs'
sub(qs,[
("var v3 = originalClientEventEnemies ? null : monsterHpV3;","var v3 = monsterHpV3;      // E26 review fix: event enemies use the same HP/strike rules as every other monster on this route;"),
("originalClientEventEnemies ? FieldMonsterRules.Health(spawn.Level) : (v3 is not null ? v3.Health(spawn.Level) : FieldMonsterRules.FieldHealth(monsterHp, spawn.Level))","v3 is not null ? v3.Health(spawn.Level) : FieldMonsterRules.FieldHealth(monsterHp, spawn.Level)"),
("originalClientEventEnemies ? \"quest-level-v1 (INFERRED)\" : v3 is not null","v3 is not null"),
("Level: originalClientEventEnemies || v3 is not null ? spawn.Level : 0","Level: v3 is not null ? spawn.Level : 0"),
])
# test: watchdog at 151 keeps open; hard limit finishes
tc='work/original-client-run/test_codex_cutscene.py'
sub(tc,[
("    ended=f.expire(s.return_since+151)\n",
"    kept=f.expire(s.return_since+151)      # E26: watchdog note only, event stays open\n"
"    assert not kept.packets and any('watchdog' in n for n in kept.notes) and f.open and f.using_cutscene_hold()\n"
"    assert not f.expire(s.return_since+152).notes\n"
"    ended=f.expire(s.return_since+F.CUTSCENE_HARD_LIMIT_S+1)\n"),
])
print('ok')
