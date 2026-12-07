#!/usr/bin/env python3
"""예상감정료 산정서 폰트 고정 (재계산 이후 마지막에 실행).

styles.xml 을 직접 수정(zip surgery)하여 폰트만 교체하므로,
수식 캐시값·서명 이미지·표 서식이 모두 보존된다.
  - 타이틀(글자크기 24 = '예상감정료 산정서')  → 에이투지체 6 SemiBold
  - 그 외 본문 전체                         → 에이투지체 3 Light
"""
import argparse, re, shutil, zipfile

FONT_BODY  = '에이투지체 3 Light'
FONT_TITLE = '에이투지체 6 SemiBold'
TITLE_SIZE = '24'   # 타이틀 글자크기


def _patch_fonts_xml(styles: str) -> str:
    m = re.search(r'(<fonts\b[^>]*>)(.*?)(</fonts>)', styles, re.S)
    if not m:
        return styles
    head, body, tail = m.group(1), m.group(2), m.group(3)

    def fix_font(fm):
        blk = fm.group(0)
        sz = re.search(r'<sz val="([^"]*)"', blk)
        target = FONT_TITLE if (sz and sz.group(1) == TITLE_SIZE) else FONT_BODY
        if re.search(r'<name val="[^"]*"\s*/>', blk):
            blk = re.sub(r'<name val="[^"]*"\s*/>', f'<name val="{target}"/>', blk)
        else:  # no name node -> insert one
            blk = blk.replace('<font>', f'<font><name val="{target}"/>', 1)
        return blk

    body = re.sub(r'<font>.*?</font>', fix_font, body, flags=re.S)
    return styles[:m.start()] + head + body + tail + styles[m.end():]


def lock(path: str):
    src, dst = path, path + '.tmp'
    zin = zipfile.ZipFile(src, 'r')
    zout = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == 'xl/styles.xml':
            data = _patch_fonts_xml(data.decode('utf-8')).encode('utf-8')
        zout.writestr(item, data)
    zin.close(); zout.close()
    shutil.move(dst, src)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('xlsx')
    a = ap.parse_args()
    lock(a.xlsx)
    print(f'폰트 고정 완료(캐시값·서명 보존): {a.xlsx}')
