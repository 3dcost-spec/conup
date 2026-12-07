#!/usr/bin/env python3
"""
예상감정료 산정서 엑셀 생성 스크립트 (이기상 표준 양식 기반)
"""

import argparse
import json
import os
from datetime import date, datetime

import openpyxl
from openpyxl.styles import Alignment, Font

# 폰트 고정: 본문 = 에이투지체 3 Light, 타이틀('예상감정료 산정서') = 에이투지체 6 SemiBold
FONT_BODY  = '에이투지체 3 Light'
FONT_TITLE = '에이투지체 6 SemiBold'


def _lock_fonts(ws):
    def _nf(f, name):
        return Font(name=name, size=f.size, bold=f.bold, italic=f.italic,
                    vertAlign=f.vertAlign, underline=f.underline,
                    strike=f.strike, color=f.color)
    for row in ws.iter_rows():
        for c in row:
            is_title = isinstance(c.value, str) and '감정료산정서' in c.value.replace(' ', '')
            c.font = _nf(c.font, FONT_TITLE if is_title else FONT_BODY)

RATES = {
    '건축사': 470112, '특급': 391791, '고급': 327056, '중급': 281925, '초급': 247213,
}

DIFFICULTY_RATIOS = {
    '단순': {'건축사': 0.40, '특급': 0.0,  '고급': 0.0,  '중급': 0.30, '초급': 0.30},
    '보통': {'건축사': 0.45, '특급': 0.0,  '고급': 0.0,  '중급': 0.30, '초급': 0.25},
    '복잡': {'건축사': 0.50, '특급': 0.10, '고급': 0.0,  '중급': 0.25, '초급': 0.15},
    '특수': {'건축사': 0.50, '특급': 0.15, '고급': 0.10, '중급': 0.15, '초급': 0.10},
}

GRADE_ORDER = ['건축사', '특급', '고급', '중급', '초급']
GRADE_ROWS  = {'건축사': 15, '특급': 16, '고급': 17, '중급': 18, '초급': 19}

CELLS = {
    'court': 'C3', 'case_no': 'C4', 'plaintiff': 'C5', 'defendant': 'C6', 'location': 'C7',
    'appraisal': 'B10',
    'overhead': 'H26', 'tech_fee': 'H27', 'truncation': 'G29',
    'note_period': 'C34', 'note_basis': 'C35',
    'submit_date': 'E38',
}

TRUNC_UNIT = 100_000


def _default_template_path() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.normpath(os.path.join(here, '..', 'templates', 'standard_template.xlsx'))


def target_sanjeong(total_with_vat: int) -> int:
    raw = total_with_vat / 1.1
    return int(round(raw / TRUNC_UNIT)) * TRUNC_UNIT


def subtotal_from_persons(persons, oh, tf):
    labor    = sum(RATES.get(g, 0) * persons.get(g, 0) for g in GRADE_ORDER)
    overhead = int(oh * labor)
    tech     = int((labor + overhead) * tf)
    return labor, overhead, tech, labor + overhead + tech


def build_result(persons, truncation, oh, tf):
    labor, overhead, tech, sub = subtotal_from_persons(persons, oh, tf)
    sanjeong = sub - truncation
    vat      = int(sanjeong * 0.1)
    return {
        'labor': labor, 'overhead': overhead, 'tech': tech,
        'subtotal': sub, 'truncation': truncation,
        'rounded': sanjeong, 'vat': vat, 'total': sanjeong + vat,
    }


def fit_persons(target_total_with_vat, difficulty, oh=1.2, tf=0.4):
    ratios = DIFFICULTY_RATIOS[difficulty]
    active = [g for g in GRADE_ORDER if ratios.get(g, 0) > 0]

    persons = {g: (1 if g in active else 0) for g in GRADE_ORDER}
    ts = target_sanjeong(target_total_with_vat)
    _, _, _, sub = subtotal_from_persons(persons, oh, tf)

    if sub < ts:
        for grade in active:
            while sub < ts:
                persons[grade] += 1
                _, _, _, sub = subtotal_from_persons(persons, oh, tf)
            if sub >= ts:
                break

    _, _, _, sub = subtotal_from_persons(persons, oh, tf)

    if sub >= ts:
        truncation = sub - ts
    else:
        truncation = sub - (sub // TRUNC_UNIT) * TRUNC_UNIT

    return persons, build_result(persons, truncation, oh, tf)


def fill_template(template_path, output_path, config):
    wb = openpyxl.load_workbook(template_path, keep_vba=False)
    ws = wb.active

    ws[CELLS['court']]     = config.get('court', '')
    ws[CELLS['case_no']]   = config.get('case_no', '')
    ws[CELLS['plaintiff']] = config.get('plaintiff', '')
    ws[CELLS['defendant']] = config.get('defendant', '')
    ws[CELLS['location']]  = config.get('location', '')

    overview = config.get('appraisal_overview', '').strip()
    items    = config.get('appraisal_text', '').strip()
    text_val = (overview + '\n' + items) if (overview and items) else (overview or items)
    ws[CELLS['appraisal']] = text_val
    ws[CELLS['appraisal']].number_format = '@'
    ws[CELLS['appraisal']].alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)

    ws['E15'] = config.get('rate_architect', RATES['건축사'])
    ws['E16'] = config.get('rate_special',   RATES['특급'])
    ws['E17'] = config.get('rate_high',      RATES['고급'])
    ws['E18'] = config.get('rate_mid',       RATES['중급'])
    ws['E19'] = config.get('rate_junior',    RATES['초급'])

    difficulty    = config.get('difficulty', '보통')
    overhead_rate = float(config.get('overhead_rate', 1.2))
    tech_fee_rate = float(config.get('tech_fee_rate', 0.4))
    persons, result = fit_persons(
        config['total_fee_with_vat'], difficulty, overhead_rate, tech_fee_rate
    )

    for grade, row in GRADE_ROWS.items():
        n = persons[grade]
        ws.cell(row=row, column=6, value=(n if n > 0 else None))

    ws[CELLS['overhead']] = overhead_rate
    ws[CELLS['tech_fee']] = tech_fee_rate
    ws[CELLS['truncation']] = result['truncation']

    ws[CELLS['note_period']] = config.get(
        'note_period', '- 감정기간: 착수 후 60일 소요'
    )
    ws[CELLS['note_basis']] = config.get(
        'note_basis',
        '- 감정료 산출 근거 - 대법원 예규 533호 16조, 2025년 건설엔지니어링 단가 적용'
    )

    submit = config.get('submit_date', date.today().isoformat())
    d = datetime.fromisoformat(submit).date() if isinstance(submit, str) else submit
    ws[CELLS['submit_date']] = f"제출일자    {d.year}년 {d.month:02d}월 {d.day:02d}일"

    _lock_fonts(ws)
    wb.save(output_path)
    return persons, result


def main():
    parser = argparse.ArgumentParser(description='예상감정료 산정서 생성 (이기상 표준 양식)')
    parser.add_argument('--template', help='생략 시 templates/standard_template.xlsx 자동 사용')
    parser.add_argument('--output',   required=True)
    parser.add_argument('--config',   required=True)
    args = parser.parse_args()

    template = args.template or _default_template_path()
    if not os.path.exists(template):
        raise FileNotFoundError(f"템플릿을 찾을 수 없습니다: {template}")

    with open(args.config, 'r', encoding='utf-8') as f:
        config = json.load(f)

    persons, result = fill_template(template, args.output, config)

    summary = {
        'template_used': template,
        'persons':       {g: persons[g] for g in GRADE_ORDER if persons.get(g, 0) > 0},
        'labor':         result['labor'],
        'overhead':      result['overhead'],
        'tech_fee':      result['tech'],
        'subtotal':      result['subtotal'],
        'truncation':    result['truncation'],
        'sanjeong':      result['rounded'],
        'vat':           result['vat'],
        'total':         result['total'],
        'output':        args.output,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
