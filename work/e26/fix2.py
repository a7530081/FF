p='work/original-client-run/bridge_front.py'
t=open(p,encoding='utf-8',newline='').read()
nl='\r\n' if '\r\n' in t else '\n'
a=("        # E26 review fix: a connection that ended mid-cutscene leaves the rules host paused (InScene); always clear it on a fresh spawn\n"
"        if self.link is not None and not self.__dict__.get('duty_intro'):\n"
"            self.scene_hold = False; self.quest_scene_hold = False\n"
"            self.link.send(type='command', name='scene off')\n").replace('\n',nl)
assert t.count(a)==1
open(p,'w',encoding='utf-8',newline='').write(t.replace(a,''))
