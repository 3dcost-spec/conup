import zipfile, re, sys
from lxml import etree
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment

ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}

def get_text(cell):
    """셀 내 단락이 여러 개면 줄바꿈으로 합치기"""
    paras = cell.findall('.//w:p', ns)
    parts = []
    for p in paras:
        t = ''.join(x.text or '' for x in p.findall('.//w:t', ns)).strip()
        if t:
            parts.append(t)
    return '\n'.join(parts) if parts else ''

def get_text_single(cell):
    """줄바꿈 없이 단순 텍스트 추출 (공종/세부공종용)"""
    return re.sub(r'\s+', ' ', ''.join(
        t.text or '' for t in cell.findall('.//w:t', ns)
    )).strip()

def clean(s):
    return re.sub(r'\s+', ' ', s).strip()

def clean_gijun(s):
    """검사기준 정리 - 숫자코드면 줄바꿈 제거, 텍스트면 줄바꿈 유지"""
    if not s:
        return s
    lines = [l.strip() for l in s.split('\n') if l.strip()]
    if all(re.match(r'^\d+$', l) for l in lines):
        return ''.join(lines)
    return s

def get_table_rows_text(table):
    return [[get_text_single(c) for c in r.findall('.//w:tc', ns)]
            for r in table.findall('.//w:tr', ns)]

def detect_type(tables):
    flat = ''.join(get_text_single(c)
                   for r in tables[0].findall('.//w:tr', ns)
                   for c in r.findall('.//w:tc', ns))
    if '현장명' in flat: return 'A'
    if '문서번호' in flat: return 'B'
    if 'CODE' in flat: return 'C'
    return 'D'

def extract_items(table):
    """검사항목 추출 - 항목내용/검사기준에 줄바꿈 보존"""
    items = []
    for row in table.findall('.//w:tr', ns):
        cells = row.findall('.//w:tc', ns)
        if not cells:
            continue
        first = get_text_single(cells[0])
        if first and re.match(r'^\d+', first):
            item  = get_text(cells[0])
            gijun = clean_gijun(get_text(cells[1])) if len(cells) > 1 else ''
            items.append((item, gijun))
    return items

def parse_A(tables):
    pages, i = [], 0
    while i < len(tables):
        rows = get_table_rows_text(tables[i])
        flat_keys = [c for r in rows for c in r]
        if '공종' in flat_keys and '세부공종' in flat_keys:
            gj = sebu = ''
            for row in rows:
                for j, c in enumerate(row):
                    if c == '공종' and j+1 < len(row): gj = clean(row[j+1])
                    if c == '세부공종' and j+1 < len(row): sebu = clean(row[j+1])
            if i+1 < len(tables):
                items = extract_items(tables[i+1])
                if gj and items:
                    pages.append({'공종': gj, '세부공종': sebu, 'items': items})
                i += 2
            else:
                i += 1
        else:
            i += 1
    return pages

def parse_B(tables):
    pages = []
    for table in tables:
        rows = get_table_rows_text(table)
        gj = sebu = ''
        for row in rows:
            if len(row) >= 2:
                key = row[0].replace(' ', '')
                if key == '공종': gj = clean(row[1])
                elif key == '세부공종': sebu = clean(row[1])
        items = extract_items(table)
        if gj and items:
            pages.append({'공종': gj, '세부공종': sebu, 'items': items})
    return pages

def parse_C(tables):
    pages, i = [], 0
    while i < len(tables):
        rows = get_table_rows_text(tables[i])
        flat = ' '.join(c for r in rows for c in r)
        if 'CODE' in flat or '공종(세부공종)' in flat:
            gj = sebu = ''
            for row in rows:
                for j, c in enumerate(row):
                    if '공종(세부공종)' in c and j+1 < len(row):
                        val = clean(row[j+1])
                        m = re.match(r'(.+?)\((.+)\)', val)
                        if m:
                            gj, sebu = m.group(1).strip(), m.group(2).strip()
                        else:
                            gj = val
            if i+1 < len(tables):
                items = extract_items(tables[i+1])
                if gj and items:
                    pages.append({'공종': gj, '세부공종': sebu, 'items': items})
            i += 3
        else:
            i += 1
    return pages

def parse_D(tables):
    pages, i = [], 0
    while i < len(tables):
        rows = get_table_rows_text(tables[i])
        gj = sebu = ''
        for row in rows:
            if len(row) >= 2:
                if row[0] == '공종': gj = clean(row[1])
                elif row[0] == '세부공종': sebu = clean(row[1])
        if gj and i+1 < len(tables):
            items = extract_items(tables[i+1])
            if items:
                pages.append({'공종': gj, '세부공종': sebu, 'items': items})
            i += 2
        else:
            i += 1
    return pages

def parse_docx(path):
    with zipfile.ZipFile(path) as z:
        xml = z.read('word/document.xml')
    root = etree.fromstring(xml)
    tables = root.findall('.//w:tbl', ns)
    dtype = detect_type(tables)
    parsers = {'A': parse_A, 'B': parse_B, 'C': parse_C, 'D': parse_D}
    return dtype, parsers[dtype](tables)

def make_xlsx(pages, out_path):
    wb = Workbook()
    hf   = Font(name='맑은 고딕', bold=True)
    df   = Font(name='맑은 고딕')
    wrap = Alignment(wrap_text=True, vertical='top')

    ws = wb.active
    ws.title = '공종'
    ws.append(['순번', '공종', '세부공종', '공종CODE', '시공사 줄임명', '감리사 줄임명'])
    for c in ws[1]: c.font = hf
    ws.column_dimensions['A'].width = 8
    ws.column_dimensions['B'].width = 25
    ws.column_dimensions['C'].width = 35
    ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 15
    ws.column_dimensions['F'].width = 15

    for idx, page in enumerate(pages, 1):
        ws.append([idx, page['공종'], page['세부공종'], None, None, None])
        for c in ws[idx+1]: c.font = df

        ws2 = wb.create_sheet(title=str(idx))
        ws2.append(['업무', '체크항목', '항목내용', '검사기준'])
        for c in ws2[1]: c.font = hf
        ws2.column_dimensions['A'].width = 12
        ws2.column_dimensions['B'].width = 10
        ws2.column_dimensions['C'].width = 55
        ws2.column_dimensions['D'].width = 20

        for item, gijun in page['items']:
            ws2.append(['기본업무', None, item, gijun])
            r = ws2.max_row
            for c in ws2[r]: c.font = df
            if '\n' in item:
                ws2.cell(r, 3).alignment = wrap
            if '\n' in gijun:
                ws2.cell(r, 4).alignment = wrap

    wb.save(out_path)

if __name__ == '__main__':
    path = sys.argv[1]
    out  = sys.argv[2]
    dtype, pages = parse_docx(path)
    print(f'양식: {dtype}형 | 공종 수: {len(pages)}')
    make_xlsx(pages, out)
    print(f'저장 완료: {out}')
