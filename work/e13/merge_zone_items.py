import sys
p = 'work/original-client-run/zone_c.py'
t = open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in t
nl = '\r\n' if crlf else '\n'
def rep(old, new):
    global t
    old = old.replace('\n', nl); new = new.replace('\n', nl)
    assert t.count(old) == 1, old[:60]
    t = t.replace(old, new)
rep("import bridge_front as bf  # noqa: E402  (stage E4 rules bridge, docs/original-client-play.md)\n",
    "import bridge_front as bf  # noqa: E402  (stage E4 rules bridge, docs/original-client-play.md)\nimport inventory_flow as flow  # noqa: E402  (items lane, work/lane-items/PATCH.md)\n")
rep("""        if 'ContainerInfo' not in skip:
            for i, cont in enumerate(CONTAINERS):
                self.ipc('ContainerInfo', p_container_info(i, cont))
""", """        inv = None
        if 'ContainerInfo' not in skip:
            # items lane: the real inventory of the rules host (taken now, so it is the state after the last zone). Without the rules
            # link, or when it does not answer, the old 23 empty ContainerInfo go out unchanged.
            inv = bf.LINK.request_inventory(10) if getattr(self.a, 'bridge', 0) and bf.LINK is not None else None
            if inv:
                for name, opc, payload in flow.login_batches(inv, CONTAINERS, log=self.L):
                    self.ipc(name, payload, opcode=opc)
                if hasattr(self.e3, 'set_inventory'):
                    self.e3.set_inventory(inv)
            else:
                for i, cont in enumerate(CONTAINERS):
                    self.ipc('ContainerInfo', p_container_info(i, cont))
""")
rep("""            m = bf.select_character(a, z, hp0=DEFAULT_HP, mp0=DEFAULT_MP)    # raises before anything here changes: the lobby refuses the login
""", """            m = bf.select_character(a, z, hp0=DEFAULT_HP, mp0=DEFAULT_MP)    # raises before anything here changes: the lobby refuses the login
            inv = getattr(bf.LINK, 'inventory', None)
            if inv and inv.get('equipped'):      # items lane: the spawn wears what the inventory has equipped (same values as the charamake record for a new character)
                z['gear_main'], z['gear_off'], z['gear_list'] = flow.spawn_models(inv['equipped'])
""")
open(p, 'w', encoding='utf-8', newline='').write(t)
print('ok crlf', crlf)
