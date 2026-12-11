# E15 copy of work/e13/inject_thm.py with a CNJ row. E13 TEST AID (labelled; copy of work/e11/inject_lobby.py with a THM row): builds a per-run lobby-characters.json through the real chara_lobby CharaMake path (ReserveName + Create)
# so the native select screen / login can be framed without the owner's hands. Customize arrays are TC ENpcBase rows recorded in
# data/original-client/appearance-tc.json companionCandidates (verified NPC appearances, not invented); names are test names.
#   python -B inject_lobby.py <out dir> <mode: select|gla-first|lnc-first>
import json, os, sys
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'e13')
RUN = os.path.join(HERE, '..', 'original-client-run'); sys.path.insert(0, RUN)
import chara_lobby as cl

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
APP = json.load(open(os.path.join(ROOT, 'data', 'original-client', 'appearance-tc.json'), encoding='utf-8'))['companionCandidates']
# (name, ClassJob, ENpcBase row for the customize, voice, guardian, month, day)
ROWS = {
    'gla': ('Aera Glad', 1, '1010357', 1, 5, 4, 12),     # Elezen female (race 2, tribe 4)
    'lnc': ('Bryn Lance', 4, '1010358', 1, 3, 7, 2),     # Lalafell male (race 3, tribe 5)
    'acn': ('Cael Tome', 26, '1008798', 1, 9, 2, 20),    # Hyur Highlander male (race 1, tribe 2)
    'mrd': ('Dara Axe', 3, '1010356', 1, 1, 9, 9),       # Hyur Midlander female (race 1, tribe 1)
    'thm': ('Ilsa Ember', 7, '1010358', 1, 3, 7, 2),
    'cnj': ('Nera Bloom', 6, '1010357', 1, 5, 4, 12),    # E15: Elezen female, same customize row as 'gla'
    'pgl': ('Pell Fist', 2, '1010357', 1, 5, 4, 12),     # E19: PGL, same customize row as 'gla' (TEST AID)
    'arc': ('Ari Bow', 5, '1010358', 1, 3, 7, 2),       # E19: ARC, same customize row as 'lnc' (TEST AID)
    'rog': ('Rook Shade', 29, '1010356', 1, 1, 9, 9),    # E22: ROG (ClassJob 29), same customize row as 'mrd' (TEST AID)
    'thmh': ('Mira Ember', 7, '1010356', 1, 1, 9, 9),    # Hyur Midlander female (race 1, tribe 1), same customize row as 'mrd' (taller: body visible under the guide icon)     # Lalafell male (race 3, tribe 5), same customize row as 'lnc'
}


def main(out, mode):
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, 'lobby-characters.json')
    if os.path.exists(path):
        raise SystemExit('exists (never overwritten): ' + path)
    order = {'select': ['gla', 'lnc', 'acn', 'mrd'], 'gla-first': ['gla'], 'lnc-first': ['lnc'], 'thm-first': ['thm'], 'thmh-first': ['thmh'], 'cnj-first': ['cnj'], 'pgl-first': ['pgl'], 'arc-first': ['arc'], 'acn-first': ['acn'], 'mrd-first': ['mrd'], 'rog-first': ['rog']}[mode]
    lob = cl.CharaLobby(path, os.path.join(out, 'careers.json'), log=print)
    if mode != 'select':
        # no legacy record: the injected one takes slot 0 (E3_AUTO_CHARA logs in with the first character of the list)
        lob.store.d['characters'] = []; lob.store.save()
    reply = lambda *x: b'R'; nack = lambda *x: b'N'
    for key in order:
        name, cls, row, voice, guardian, month, day = ROWS[key]
        cz = APP[row]['customize26']
        req = cl.parse_request(cl.build_request(10, 1, name))
        _, res = lob.handle(req, (cl.DEFAULT_WORLD_ID, cl.DEFAULT_WORLD_NAME), None, reply, nack)
        js = cl.chara_make_json(cz, voice, guardian, month, day, cls)
        out_, _ = lob.handle(cl.parse_request(cl.build_request(11, 2, name, js)), (cl.DEFAULT_WORLD_ID, cl.DEFAULT_WORLD_NAME), res, reply, nack)
        print('created', name, 'class', cls, 'customize from ENpcBase', row, 'reply op', out_[0][0] if out_ else None)
    d = json.load(open(path, encoding='utf-8'))
    for r in d['characters']:
        r['source'] = r.get('source', '') + ' | E13 TEST AID injected record (customize = ENpcBase row, see work/e13/inject_thm.py)' \
            if r['careerCharacterId'] != 'local-tester' else r['source']
    json.dump(d, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print([(r['slot'], r['name'], r['firstClass'], r['race'], r['gender']) for r in d['characters']])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
