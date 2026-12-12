"""adapt-mail: every TC text row the design and code cite, re-read from the installed TC sheets (read-only), plus the header strings hard-coded
in RunService.Mail.cs (from the patch). Run from the repo root:
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/adapt-mail/check_sheet_rows.py"""
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/story'))
import _msq_schema as S  # noqa: E402

EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
ADDON = {420: '莫古郵件', 423: '收件箱', 430: '領取全部', 431: '刪除', 437: '來自管理員的系統郵件數量，最多可以保留10封郵件。',
         438: '帶有特別禮品的郵件數量，最多可以保留20封郵件。', 439: '好友發來道具的郵件數量，最多可以保留20格的道具。',
         1106: None, 1114: None, 1807: '好友郵件', 1808: '特典與商城道具郵件', 1809: '遊戲管理員郵件', 1810: '配發特典及商城道具', 1811: None,
         1853: '目前分類暫無郵件。', 1854: None, 1855: None, 1856: None, 1857: None, 1867: '目前分類的郵箱已被填滿80%。',
         1868: '目前分類的郵件已達到上限。', 1869: '目前分類郵件的未領取道具數已滿。'}
LOG = {26: '郵件已刪除。', 27: '從郵件中獲得了〔…〕〔…〕。', 28: '從郵件中獲得了〔…〕Gil。', 370: '無法進行郵件操作。', 376: '無法刪除郵件。',
       377: '無法刪除有附件道具的郵件。', 378: '無法刪除有附件Gil的郵件。', 482: '無法查看郵件。', 678: '無法接受郵件中的珍稀道具，背包中已有同樣的物品。',
       1473: '背包已滿，無法獲得物品。', 3902: '郵箱已滿，未能收到新郵件。', 3903: '郵箱剩餘空間較少，請及時刪除不必要的郵件。'}
n = ok = 0


def check(name, cond):
    global n, ok
    n += 1; ok += bool(cond)
    print(('PASS ' if cond else 'FAIL ') + name)


addon = S.read(EXD, 'Addon', rows=set(ADDON))
for r, want in ADDON.items():
    got = addon.get(r, {}).get('Column0')
    check(f'Addon {r} present' + ('' if want is None else f' = {want}'), got and (want is None or got == want))
log = S.read(EXD, 'LogMessage', rows=set(LOG))
for r, want in LOG.items():
    check(f'LogMessage {r} = {want}', log.get(r, {}).get('Column5') == want)
# params of 27/28: Item = IntegerParameter(1) (e8 02), qty = IntegerParameter(2) (e8 03); 28 number of IntegerParameter(1)
check('LogMessage 27 macro: Item param 1 then qty param 2', 'ff054974656de80201' in log[27]['Column5RawHex'] and 'e80302' in log[27]['Column5RawHex'])
check('LogMessage 28 macro: number param 1', log[28]['Column5RawHex'].find('e802') > 0)
enpc = S.read(EXD, 'ENpcResident', rows={1003567, 1001176, 1005989})
check('ENpcResident postman name 郵差莫古利 (1003567, 1001176, 1005989)', all(enpc[r]['Column0'] == '郵差莫古利' for r in enpc) and len(enpc) == 3)
ct = S.read(EXD, 'CustomTalk', rows={720898})
check('CustomTalk 720898 (0xB0002) = CmnDefMogLetter_00002', any(v == 'CmnDefMogLetter_00002' for v in ct[720898].values()))
patch = (Path(__file__).parent / 'adapt-mail.patch').read_text(encoding='utf-8')
for row, name in ((1808, 'MailRewardHeader'), (1809, 'MailSystemHeader')):
    m = re.search(r'%s = new\("Addon", %d, "Column0", "([^"]+)"\)' % (name, row), patch)
    check(f'patch {name} text equals Addon {row}', m and m.group(1) == addon[row]['Column0'])
print(f'{ok}/{n}')
sys.exit(0 if ok == n else 1)
