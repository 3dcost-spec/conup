"""
대규모(20건+) 감정사항 처리 헬퍼 라이브러리
인천 2024가합56701 사건 v1 → v14 학습 결과를 모듈화한 도구.

사용법:
    from references.large_scale_helpers import (
        clone_item_block, set_para_text_keep_format,
        insert_page_breaks, insert_header_table,
        add_footnote, replace_party_name_globally,
        verify_all
    )

핵심 원칙: "1-1을 마스터 템플릿으로 삼아 통째로 deepcopy"
"""

from copy import deepcopy
from lxml import etree
import re
import os
import shutil
import zipfile

NS_W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS = '{' + NS_W + '}'


# ============================================================
# 기본 텍스트 헬퍼
# ============================================================
def get_p_text(p_el):
    """w:p element의 모든 텍스트 추출"""
    return ''.join([t.text or '' for t in p_el.findall('.//' + NS + 't')]).strip()


def set_para_text_keep_format(para_el, new_text):
    """단락의 모든 텍스트를 교체하되 첫 run의 rPr(서식)은 그대로 유지.
       추가 run·proofErr 등은 모두 제거하여 단일 run으로 정리.
       footnoteReference 포함 run은 유지."""
    runs = para_el.findall(NS + 'r')
    if not runs:
        r = etree.SubElement(para_el, NS + 'r')
        t = etree.SubElement(r, NS + 't')
        t.text = new_text
        t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
        return

    first_r = runs[0]
    for t in first_r.findall(NS + 't'):
        first_r.remove(t)
    for lpb in first_r.findall(NS + 'lastRenderedPageBreak'):
        first_r.remove(lpb)
    new_t = etree.SubElement(first_r, NS + 't')
    new_t.text = new_text
    new_t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')

    # 첫 run 외 모두 제거 (단, footnoteReference 포함 run은 유지)
    for child in list(para_el):
        if child.tag == NS + 'r' and child is not first_r:
            if child.find(NS + 'footnoteReference') is not None:
                continue
            para_el.remove(child)
        elif child.tag == NS + 'proofErr':
            para_el.remove(child)


def set_cell_text(cell, new_text):
    """표 셀의 텍스트를 첫 단락 첫 run 서식 보존하면서 갱신.
       추가 단락 element는 제거 (셀 높이 늘어남 방지)."""
    if not cell.paragraphs:
        return
    p0 = cell.paragraphs[0]
    if p0.runs:
        p0.runs[0].text = new_text
        for r in p0.runs[1:]:
            r.text = ''
    else:
        p0.add_run(new_text)
    for p in list(cell.paragraphs[1:]):
        p._element.getparent().remove(p._element)


# ============================================================
# 서식 signature 비교 (검증용)
# ============================================================
def get_para_signature(para_el):
    """단락의 서식 signature 추출 (pPr + 첫 run rPr, 텍스트 제외)"""
    pPr = para_el.find(NS + 'pPr')
    pPr_xml = etree.tostring(pPr).decode() if pPr is not None else 'no-pPr'
    pPr_xml = re.sub(r'\sxmlns(?::[a-zA-Z0-9]+)?="[^"]+"', '', pPr_xml)
    runs = para_el.findall(NS + 'r')
    rPr_xml = ''
    if runs:
        rPr = runs[0].find(NS + 'rPr')
        if rPr is not None:
            rPr_xml = etree.tostring(rPr).decode()
            rPr_xml = re.sub(r'\sxmlns(?::[a-zA-Z0-9]+)?="[^"]+"', '', rPr_xml)
    return pPr_xml + '||' + rPr_xml


# ============================================================
# 1-1 영역 element 추출 + 1-2~1-N 통째 교체 (규칙 11)
# ============================================================
def find_item_paragraph(body, item_num):
    """body 자식 element 중 '감정사항 N' 단락 element 반환"""
    target_text = f'감정사항 {item_num}'
    for child in body:
        if child.tag != NS + 'p':
            continue
        if get_p_text(child) == target_text:
            return child
    return None


def extract_item1_template_elements(doc, item1_num='1-1', item2_num='1-2'):
    """1-1 영역의 단락 element들을 통째 deepcopy하여 템플릿 리스트 반환.
       (이미지 단락은 drawing 제거하여 빈 단락으로)"""
    body = doc.paragraphs[0]._element.getparent()
    item1_el = find_item_paragraph(body, item1_num)
    item2_el = find_item_paragraph(body, item2_num)

    template_elements = []
    collecting = False
    for child in body:
        if child is item1_el:
            collecting = True
        if not collecting:
            continue
        if child is item2_el:
            break
        if child.tag == NS + 'p':
            template_elements.append(deepcopy(child))

    # 이미지 단락에서 drawing 제거
    for el in template_elements:
        for r in el.findall(NS + 'r'):
            drawing = r.find(NS + 'drawing')
            if drawing is not None:
                r.remove(drawing)
                el.remove(r)

    return template_elements


def find_end_marker_body(doc, last_item_num):
    """본문 '5. 결론'(목차 아닌) element 반환.
       점선 '·' 포함 여부로 본문/목차 구분."""
    body = doc.paragraphs[0]._element.getparent()
    last_item_el = find_item_paragraph(body, last_item_num)
    if last_item_el is None:
        return None

    found_last = False
    for child in body:
        if child is last_item_el:
            found_last = True
            continue
        if not found_last:
            continue
        if child.tag == NS + 'p':
            txt = get_p_text(child)
            if re.match(r'^5\.\s*결\s*론$', txt) and '·' not in txt:
                return child
    return None


# ============================================================
# 페이지 나누기 (규칙 12)
# ============================================================
def extract_page_break_template(doc, item1_num='1-1', item2_num='1-2'):
    """1-1 영역 끝의 페이지 나누기 단락 element를 deepcopy하여 반환"""
    body = doc.paragraphs[0]._element.getparent()
    item1_el = find_item_paragraph(body, item1_num)
    item2_el = find_item_paragraph(body, item2_num)

    collecting = False
    for child in body:
        if child is item1_el:
            collecting = True
        if not collecting:
            continue
        if child is item2_el:
            break
        if child.tag == NS + 'p':
            for r in child.findall(NS + 'r'):
                for br in r.findall(NS + 'br'):
                    if br.get(NS + 'type') == 'page':
                        return deepcopy(child)
    return None


def insert_page_breaks(doc, item_nums):
    """모든 1-N의 시작 직전 + 5장 결론 직전에 페이지 나누기 삽입.
       (1-1은 이미 끝에 있으므로 1-2부터)"""
    pb_template = extract_page_break_template(doc, item_nums[0], item_nums[1])
    if pb_template is None:
        return 0

    body = doc.paragraphs[0]._element.getparent()
    inserted = 0
    for i in range(1, len(item_nums)):
        item_el = find_item_paragraph(body, item_nums[i])
        if item_el is not None:
            item_el.addprevious(deepcopy(pb_template))
            inserted += 1

    end_marker = find_end_marker_body(doc, item_nums[-1])
    if end_marker is not None:
        end_marker.addprevious(deepcopy(pb_template))
        inserted += 1
    return inserted


# ============================================================
# 검은색 "감정의견" 헤더 표 (규칙 13)
# ============================================================
def extract_header_table_template(doc, item1_num='1-1', item2_num='1-2'):
    """1-1 영역의 첫 번째 w:tbl을 deepcopy하여 반환 (감정의견 헤더 표)"""
    body = doc.paragraphs[0]._element.getparent()
    item1_el = find_item_paragraph(body, item1_num)
    item2_el = find_item_paragraph(body, item2_num)

    collecting = False
    for child in body:
        if child is item1_el:
            collecting = True
            continue
        if not collecting:
            continue
        if child is item2_el:
            break
        if child.tag == NS + 'tbl':
            return deepcopy(child)
    return None


def insert_header_tables(doc, item_nums_from_2):
    """1-2 이후 각 항목의 부제 다음에 감정의견 헤더 표 삽입"""
    tbl_template = extract_header_table_template(doc)
    if tbl_template is None:
        return 0

    body = doc.paragraphs[0]._element.getparent()
    inserted = 0
    for num in item_nums_from_2:
        item_el = find_item_paragraph(body, num)
        if item_el is None:
            continue
        # 다음 element가 부제 (보통 첫 단락)
        next_el = item_el.getnext()
        if next_el is None or next_el.tag != NS + 'p':
            continue
        new_tbl = deepcopy(tbl_template)
        next_el.addnext(new_tbl)
        inserted += 1
    return inserted


# ============================================================
# 하자보수공사비 1행 2열 표 (규칙 15)
# ============================================================
def extract_cost_table_template(doc):
    """'하자보수공사비 (VAT 포함) | 원' 형식의 1행 2열 표 deepcopy.
       페이지나누기 br 제거, 금액 비움."""
    for t in doc.tables:
        if len(t.rows) != 1 or len(t.columns) != 2:
            continue
        full_text = ''.join(p.text for c in t.rows[0].cells for p in c.paragraphs)
        if '하자보수공사비' in full_text and 'VAT' in full_text and '총공사비' not in full_text:
            template = deepcopy(t._element)
            # 페이지나누기 제거
            for br in template.findall('.//' + NS + 'br'):
                if br.get(NS + 'type') == 'page':
                    parent_r = br.getparent()
                    parent_r.remove(br)
                    if not list(parent_r):
                        parent_r.getparent().remove(parent_r)
            # 오른쪽 셀 금액 비우고 "원"만 유지
            rows = template.findall(NS + 'tr')
            cells = rows[0].findall(NS + 'tc')
            if len(cells) >= 2:
                for t_el in cells[1].findall('.//' + NS + 't'):
                    text = t_el.text or ''
                    if '원' in text:
                        t_el.text = '원'
                    else:
                        t_el.text = ''
            return template
    return None


def insert_cost_tables(doc, item_nums):
    """각 1-N의 '3) 소결' 본문 직후에 보수비 표 삽입.
       (1-1에 이미 표가 있으면 중복 회피)"""
    cost_template = extract_cost_table_template(doc)
    if cost_template is None:
        return 0

    body = doc.paragraphs[0]._element.getparent()
    inserted = 0
    for num in item_nums:
        item_el = find_item_paragraph(body, num)
        if item_el is None:
            continue
        # 다음 항목 또는 5장 결론까지 범위
        next_item_text = None
        nxt_idx = item_nums.index(num) + 1
        if nxt_idx < len(item_nums):
            next_item_text = f'감정사항 {item_nums[nxt_idx]}'

        # 소결 본문 + 기존 보수비 표 존재 여부 검사
        cur = item_el.getnext()
        soolat_header_found = False
        soolat_body_el = None
        already_has_cost_table = False
        while cur is not None:
            if cur.tag == NS + 'p':
                txt = get_p_text(cur)
                if next_item_text and txt == next_item_text:
                    break
                if re.match(r'^5\.\s*결\s*론$', txt) and '·' not in txt:
                    break
                if txt == '3) 소결':
                    soolat_header_found = True
                elif soolat_header_found and txt and soolat_body_el is None:
                    soolat_body_el = cur
            elif cur.tag == NS + 'tbl' and soolat_header_found:
                cell_text = ''.join([t.text or '' for t in cur.findall('.//' + NS + 't')])
                if '하자보수공사비' in cell_text and 'VAT' in cell_text:
                    already_has_cost_table = True
                    break
            cur = cur.getnext()

        if already_has_cost_table:
            continue
        if soolat_body_el is None:
            continue

        new_tbl = deepcopy(cost_template)
        soolat_body_el.addnext(new_tbl)
        inserted += 1
    return inserted


# ============================================================
# 각주(footnote) 처리 (규칙 14)
# ============================================================
def convert_to_eumseum_style(text):
    """공식 문어체 → 음슴체 변환 (피고측 의견 PDF 용)"""
    replacements = [
        ('합니다', '함'),
        ('아닙니다', '아님'),
        ('입니다', '임'),
        ('없습니다', '없음'),
        ('있습니다', '있음'),
        ('됩니다', '됨'),
        ('했습니다', '했음'),
        ('였습니다', '였음'),
        ('하였습니다', '하였음'),
        ('하여 주시기 바랍니다', '하여 줄 것을 요청함'),
        ('주시기 바랍니다', '줄 것을 요청함'),
    ]
    for old, new in replacements:
        text = text.replace(old, new)
    return text


def add_footnotes_to_docx(docx_path, item_to_text):
    """docx 파일을 풀어서 footnotes.xml에 새 footnote 추가하고 다시 zip.
       item_to_text: {'1-2': '본문...', '1-3': '본문...', ...}
       반환: {'1-2': fn_id_4, '1-3': fn_id_5, ...}"""
    WORK = '/tmp/_fn_unpack'
    if os.path.exists(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)
    with zipfile.ZipFile(docx_path) as zf:
        zf.extractall(WORK)

    fn_path = os.path.join(WORK, 'word', 'footnotes.xml')
    fn_tree = etree.fromstring(open(fn_path, 'rb').read())

    # 1-1의 footnote id=3 템플릿
    fn3_template = None
    template_rpr_xml = None
    for fn in fn_tree.findall(NS + 'footnote'):
        if fn.get(NS + 'id') == '3':
            fn3_template = fn
            # 텍스트 run rPr 추출
            for r in fn.findall('.//' + NS + 'r'):
                rpr = r.find(NS + 'rPr')
                if rpr is None:
                    continue
                rfonts = rpr.find(NS + 'rFonts')
                sz = rpr.find(NS + 'sz')
                if rfonts is not None and sz is not None and sz.get(NS + 'val') == '20':
                    template_rpr_xml = etree.tostring(rpr)
                    break
            break

    if fn3_template is None:
        return {}

    # 새 footnote 생성
    next_id = 4
    new_ids = {}
    for num in sorted(item_to_text.keys(), key=lambda s: int(s.split('-')[1])):
        new_fn = deepcopy(fn3_template)
        new_fn.set(NS + 'id', str(next_id))
        target_p = new_fn.findall(NS + 'p')[0]
        # footnoteRef run 보존
        ref_run = None
        for r in target_p.findall(NS + 'r'):
            if r.find(NS + 'footnoteRef') is not None:
                ref_run = r
                break
        for child in list(target_p):
            if child.tag in (NS + 'r', NS + 'proofErr'):
                target_p.remove(child)
        if ref_run is not None:
            target_p.append(ref_run)
        new_r = etree.SubElement(target_p, NS + 'r')
        # 폰트 rPr 강제 적용
        if template_rpr_xml is not None:
            new_rpr = etree.fromstring(template_rpr_xml)
            new_r.append(new_rpr)
        new_t = etree.SubElement(new_r, NS + 't')
        new_t.text = ' [피고측 의견] ' + item_to_text[num]
        new_t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
        fn_tree.append(new_fn)
        new_ids[num] = next_id
        next_id += 1

    with open(fn_path, 'wb') as f:
        f.write(b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n')
        f.write(etree.tostring(fn_tree, xml_declaration=False, encoding='UTF-8'))

    # zip 재구성
    with zipfile.ZipFile(docx_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for rd, _, files in os.walk(WORK):
            for f in files:
                ap = os.path.join(rd, f)
                arc = os.path.relpath(ap, WORK).replace(os.sep, '/')
                zf.write(ap, arc, compress_type=zipfile.ZIP_DEFLATED)

    return new_ids


# ============================================================
# 매트릭스 엑셀 연동 (규칙 16)
# ============================================================
def load_matrix_excel(xlsm_path):
    """매트릭스 엑셀에서 항목별 공종·원가 데이터 추출.
       반환: {'1-1': {'title': ..., 'works': [...], 'cost': {...}}, ...}"""
    import openpyxl
    wb = openpyxl.load_workbook(xlsm_path, data_only=True, keep_vba=False)

    result = {}

    # 시트 1: 공종 추출
    sheet1_names = [n for n in wb.sheetnames if '수량산출서' in n]
    if sheet1_names:
        ws1 = wb[sheet1_names[0]]
        current_item = None
        for r in range(1, ws1.max_row + 1):
            a = ws1.cell(row=r, column=1).value
            if a:
                m = re.match(r'^(1-\d+)\.\s*(.+)$', str(a).strip())
                if m:
                    current_item = m.group(1)
                    result[current_item] = {
                        'title': m.group(2),
                        'works': [],
                        'cost': {},
                    }
                    continue
            if current_item:
                pum = ws1.cell(row=r, column=2).value
                if pum:
                    result[current_item]['works'].append({
                        'pum': str(pum),
                        'spec': str(ws1.cell(row=r, column=3).value or ''),
                        'qty': ws1.cell(row=r, column=7).value or 0,
                        'unit': str(ws1.cell(row=r, column=4).value or ''),
                    })

    # 시트 6: 원가 추출
    sheet6_names = [n for n in wb.sheetnames if '원가계산서' in n and '총괄' not in n]
    if sheet6_names:
        ws6 = wb[sheet6_names[0]]
        for r in range(3, ws6.max_row + 1):
            num_raw = ws6.cell(row=r, column=1).value
            if num_raw and str(num_raw).startswith('1-'):
                num = str(num_raw).strip()
                if num not in result:
                    result[num] = {'title': '', 'works': [], 'cost': {}}
                result[num]['cost'] = {
                    'mat': ws6.cell(row=r, column=6).value or 0,
                    'lab': ws6.cell(row=r, column=7).value or 0,
                    'exp': ws6.cell(row=r, column=8).value or 0,
                    'direct': ws6.cell(row=r, column=9).value or 0,
                    'vat_total': ws6.cell(row=r, column=21).value or 0,
                }

    return result


# ============================================================
# 일괄 치환 (규칙 17)
# ============================================================
def replace_party_name_globally(docx_path, old_name, new_name):
    """피고명 등을 docx 내 모든 xml 파일에서 일괄 치환"""
    WORK = '/tmp/_rename_unpack'
    if os.path.exists(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)
    with zipfile.ZipFile(docx_path) as zf:
        zf.extractall(WORK)

    target_files = [
        'word/document.xml', 'word/footnotes.xml', 'word/endnotes.xml',
        'word/header1.xml', 'word/header2.xml', 'word/header3.xml',
        'word/footer1.xml', 'word/footer2.xml', 'word/footer3.xml',
    ]
    total = 0
    for tf in target_files:
        fp = os.path.join(WORK, tf)
        if not os.path.exists(fp):
            continue
        tree = etree.fromstring(open(fp, 'rb').read())
        count = 0
        for t in tree.iter(NS + 't'):
            if t.text and old_name in t.text:
                t.text = t.text.replace(old_name, new_name)
                count += 1
        if count > 0:
            with open(fp, 'wb') as f:
                f.write(b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n')
                f.write(etree.tostring(tree, xml_declaration=False, encoding='UTF-8'))
            total += count

    with zipfile.ZipFile(docx_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for rd, _, files in os.walk(WORK):
            for f in files:
                ap = os.path.join(rd, f)
                arc = os.path.relpath(ap, WORK).replace(os.sep, '/')
                zf.write(ap, arc, compress_type=zipfile.ZIP_DEFLATED)

    return total


# ============================================================
# 통합 검증 (규칙 18)
# ============================================================
def verify_all(docx_path, base_num='1-1'):
    """대규모 작업 완료 후 통합 검증.
       반환: (all_ok: bool, report: list of strings)"""
    from docx import Document
    doc = Document(docx_path)
    body = doc.paragraphs[0]._element.getparent()
    body_children = list(body)

    items_body_idx = {}
    for ci, child in enumerate(body_children):
        if child.tag != NS + 'p':
            continue
        m = re.match(r'^감정사항 (1-\d+)$', get_p_text(child))
        if m:
            items_body_idx[m.group(1)] = ci

    items_sorted = sorted(items_body_idx.keys(), key=lambda s: int(s.split('-')[1]))
    report = []
    all_ok = True

    report.append(f"감정사항 총 {len(items_sorted)}개 발견")
    report.append(f"{'항목':6s}|{'PB':4s}|{'HDR':5s}|{'IMG':5s}|{'FN':6s}|{'표':5s}|{'폰트':6s}|결과")

    base_sig = get_para_signature(body_children[items_body_idx[base_num]])

    for idx, num in enumerate(items_sorted):
        ci = items_body_idx[num]

        # PB
        has_pb = False
        if ci > 0:
            prev = body_children[ci - 1]
            if prev.tag == NS + 'p':
                for br in prev.findall('.//' + NS + 'br'):
                    if br.get(NS + 'type') == 'page':
                        has_pb = True

        # 범위
        end_ci = len(body_children)
        if idx + 1 < len(items_sorted):
            end_ci = items_body_idx[items_sorted[idx + 1]]
        else:
            for j in range(ci + 1, len(body_children)):
                c = body_children[j]
                if c.tag == NS + 'p':
                    t = get_p_text(c)
                    if re.match(r'^5\.\s*결\s*론$', t) and '·' not in t:
                        end_ci = j
                        break

        has_header_tbl = False
        has_image = False
        fn_id = None
        has_cost_tbl = False
        for j in range(ci + 1, end_ci):
            c = body_children[j]
            if c.tag == NS + 'tbl':
                cell_text = ''.join([t.text or '' for t in c.findall('.//' + NS + 't')])
                if '감정의견' in cell_text and not has_header_tbl:
                    has_header_tbl = True
                if '하자보수공사비' in cell_text and 'VAT' in cell_text:
                    has_cost_tbl = True
            elif c.tag == NS + 'p':
                if c.findall('.//' + NS + 'drawing'):
                    has_image = True
                refs = c.findall('.//' + NS + 'footnoteReference')
                if refs and fn_id is None:
                    fn_id = refs[0].get(NS + 'id')

        cur_sig = get_para_signature(body_children[ci])
        font_ok = cur_sig == base_sig

        status = has_pb and has_header_tbl and has_image and fn_id and has_cost_tbl and font_ok
        if not status:
            all_ok = False

        marks = ['✓' if x else '✗' for x in (has_pb, has_header_tbl, has_image, fn_id, has_cost_tbl, font_ok)]
        report.append(f"{num:6s}|{marks[0]:4s}|{marks[1]:5s}|{marks[2]:5s}|{marks[3]:6s}|{marks[4]:5s}|{marks[5]:6s}|{'✓' if status else '✗'}")

    # 각주 폰트 검증
    with zipfile.ZipFile(docx_path) as zf:
        fn_xml = zf.read('word/footnotes.xml')
    fn_tree = etree.fromstring(fn_xml)
    fn_issues = 0
    for fn in fn_tree.findall(NS + 'footnote'):
        fid = fn.get(NS + 'id')
        if not fid or not fid.isdigit():
            continue
        if int(fid) < 3:
            continue
        for r in fn.findall('.//' + NS + 'r'):
            if r.find(NS + 'footnoteRef') is not None:
                continue
            if r.find(NS + 't') is None:
                continue
            rpr = r.find(NS + 'rPr')
            if rpr is None:
                fn_issues += 1
                all_ok = False
                report.append(f"  ✗ footnote id={fid}: rPr 누락")
                break
            sz = rpr.find(NS + 'sz')
            if sz is None or sz.get(NS + 'val') != '20':
                fn_issues += 1
                all_ok = False
                report.append(f"  ✗ footnote id={fid}: 크기 sz=20 아님")
                break

    if fn_issues == 0:
        report.append(f"각주 폰트·크기: ✓ 전체 통일")

    report.append(f"\n최종: {'✓ ALL OK' if all_ok else '✗ 이슈 발견'}")
    return all_ok, report
