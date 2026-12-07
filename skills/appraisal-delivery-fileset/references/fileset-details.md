# appraisal-delivery-fileset — 세부 기준

> [SKILL.md](../SKILL.md)에서 분리한 세부 기준이다(공통규칙 규칙 4). 내용은 원문 그대로 옮겼다.

## 2. 측별 내역서 생성


공통 단가 워크북에서 **해당 측 금액만 분리한 독립 파일**을 만든다. 재판부·상대방이 공통 워크북을 열어 다른 측 금액까지 보게 하지 않는다.

### 8시트 구성

| 시트 | 내용 |
|---|---|
| 0.표지 | 사건정보 · **감정금액** · 원가 구성 8행 · 단가기준 주석 |
| 1.원가계산서 | 조달청 제비율 12항목 + 미계상 사유 |
| 2.감정내역서 | 그룹별 수량·단가·금액 + 합계(직접공사비 명기) |
| 3.일위대가(호표) | 호표별 재·노·경·합계단가 |
| 4.상세 일위대가표 | 호표별 구성자원 전개 |
| 5.자재단가표 | 단가 + 출처 |
| 6.노임단가표 | 직종별 시중노임 |
| 7.대표 보수규격 | 공법 요약 |

### 선택 항목 처리

한쪽에만 계상되는 항목(예: 채택 여부가 재판부 판단인 도장 항목)은 **행을 지우지 않고 「미계상」으로 음영 표시**한다. 어느 항목이 왜 빠졌는지 한눈에 보여야 한다.

3~7시트는 공통 워크북에서 셀 값·서식·병합·열너비를 그대로 복사한다.

```python
for row in src.iter_rows():
    for cl in row:
        nc = dst.cell(cl.row, cl.column)
        nc.value = cl.value
        if cl.has_style:
            nc.font = copy.copy(cl.font); nc.border = copy.copy(cl.border)
            nc.fill = copy.copy(cl.fill); nc.number_format = cl.number_format
            nc.alignment = copy.copy(cl.alignment)
for k, v in src.column_dimensions.items(): dst.column_dimensions[k].width = v.width
for rng in src.merged_cells.ranges: dst.merge_cells(str(rng))
```

---

## 최종 폴더 트리 예시


```
03_감정서/
├─ 00_번호체계(원고기준).xlsx
├─ 00_일위대가_작성용(원피고공통).xlsx
├─ AGENTS.md
├─ 00_근거자료/
├─ 01_원고측/
│   ├─ 01_원고측_사건번호_감정보고서.docx
│   ├─ 02_원고측_사건번호_내역서.xlsx
│   ├─ 03_원고측_사건번호_수량산출서.xlsx
│   └─ 04_원고측_사건번호_항목별사진.xlsx
├─ 02_피고측/  (동일 4종)
├─ 03_검수_인수인계/
├─ 04_현장조사사진첩/
└─ _이력_YYYYMMDD/          ← 정리 기록·구판 보관
```
