import sys; sys.path.insert(0, 'D:/Download/remake/work/e19/edits')
from ed import rep
BF = 'D:/Download/remake/work/original-client-run/bridge_front.py'
rep(BF, """        if cmd.split()[0] == 'invtest':
            return self._inv_test(cmd)
""", """        if cmd.split()[0] == 'invtest':
            return self._inv_test(cmd)
        if cmd.split()[0] == 'gauge':      # E19 TEST AID: 'gauge <hex payload>' sends a raw 987 and mutes r_gauge; 'gauge off' unmutes
            arg = cmd.split()[1] if len(cmd.split()) > 1 else ''
            if arg == 'off':
                self.gauge_raw_mute = False; self.gauge_key = None; self.L('GAUGE TESTAID raw off'); return
            try:
                payload = bytes.fromhex(arg)
            except ValueError:
                self.L('GAUGE TESTAID bad hex %r' % arg); return
            self.gauge_raw_mute = True
            self.c.ipc(gp.PKT_ACTOR_GAUGE, payload.ljust(16, b'\0')[:16])
            self.L('GAUGE TESTAID raw %s (r_gauge muted)' % payload.hex()); return
        if cmd.split()[0] == 'status' and len(cmd.split()) >= 3:     # E19 TEST AID: 'status <id> <secs>' front-held player status
            sid, secs = int(cmd.split()[1]), float(cmd.split()[2])
            self.front_status = self.__dict__.get('front_status', {})
            self.front_status[sid] = dict(status=sid, param=0, until=time.time() + secs)
            self._player_status(force=True); self.L('STATUS TESTAID %d for %.0f s' % (sid, secs)); return
""")
rep(BF, """            sp = self.__dict__.get('sprint')
            self.L('CT104 status off %d (source %#x)' % (sid, p3))
            if sp and sp['status'] == sid:
                self.sprint = None; self._player_status(force=True); return
            fs = self.__dict__.get('front_status', {})
            if sid in fs:
                fs.pop(sid, None); self._player_status(force=True); return
            if self.link:
                self.link.send(type='status-off', statusId=sid)""", """            sp = self.__dict__.get('sprint')
            self.L('CT104 status off %d (source %#x)' % (sid, p3))
            # owner session play-1796683808 (F:34828): the food status 48 came back at once because the rules' own copy was never told
            if sp and sp['status'] == sid:
                self.sprint = None
            self.__dict__.get('front_status', {}).pop(sid, None)
            rid = self.rules_player
            if rid in self.status_lists:          # drop the local copy now; the rules answer with a fresh list
                self.status_lists[rid] = [st for st in self.status_lists[rid] if int(st.get('statusId') or 0) != sid]
            self._player_status(force=True)
            if self.link:
                self.link.send(type='status-off', statusId=sid)""")
print('ok')
