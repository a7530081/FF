# c5-sys-emotes hooks (integrator only; inert unless OF_E27_EMOTES=1)
One optional front line, diagnostic log only. In work/original-client-run/bridge_front.py, AFTER the line
`            self.L('CT500 emote %d flags %#x target %#x' % (emote, p3, tgt))` (inside `elif cmd == self.CT_EMOTE:`):
```
            if e27em.on(): self.L(e27em.log_line(emote, tgt))   # E27 c5-sys-emotes (log only)
```
and near the other optional imports: `import e27_emotes_gate as e27em   # noqa: E402`. No host hook is needed (QuestHost.OnEmote / QuestRules.Emote already credit).
Add OF_E27_EMOTES to the suite runner's unset list.

(FINAL re-check at HEAD f61df076: the anchor line `self.L('CT500 emote %d flags %#x target %#x' % (emote, p3, tgt))` occurs exactly once, work/original-client-run/bridge_front.py:2070, inside the CT_EMOTE branch. The hook is optional and log-only; the patch is complete without it.)
