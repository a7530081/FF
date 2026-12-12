import sys
path = sys.argv[1]
def sub(anchor, line, before=False):
    s = open(path, encoding='utf-8', newline='').read()   # keep the file's own line endings
    eol = '\r\n' if '\r\n' in s else '\n'
    assert s.count(anchor) == 1, (anchor, s.count(anchor))
    i = s.index(anchor); ls = s.rfind('\n', 0, i) + 1; ind = s[ls:i]
    if before: s = s[:ls] + ind + line + eol + s[ls:]
    else:
        le = s.index('\n', i) + 1; s = s[:le] + ind + line + eol + s[le:]
    open(path, 'w', encoding='utf-8', newline='').write(s)
sub('import weather_front as wf', 'import adapt_mail as amf          # adapt-mail HOOK (work/e27/lanes/adapt-mail): every use is behind OF_ADAPT_MAIL* (default off)')
sub('if stf is not None and self._store_client(op, p):', 'if amf.on_client_packet(self, op, p): return   # adapt-mail HOOK (OF_ADAPT_MAIL + OF_ADAPT_MAIL_352 for 352)', before=True)
sub("if stf is not None and self._store_on() and text.split()[:1] == ['store']:", 'if amf.on_chat(self, ch[1]): return   # adapt-mail HOOK (`mail ...` chat, OF_ADAPT_MAIL=1)', before=True)
sub('def r_status_off_result(self, m):', 'def r_mail_result(self, m): amf.on_result(self, m)   # adapt-mail HOOK', before=True)
