"""
build_hwpx_generic.py
─────────────────────────────────────────────────────────────────
한글(HWPX) 감정서 초안 생성 — 범용 빌드 스크립트
appraisal-draft 스킬에서 호출하여 사용한다.

사용법:
    python3 build_hwpx_generic.py --case-json case_info.json --out output.hwpx

case_info.json 예시:
{
  "case_no":        "2024가단5320010",
  "case_name":      "공사대금",
  "court":          "서울중앙지방법원 민사901단독",
  "plaintiff":      "고려특수건업 주식회사",
  "defendant":      "홍용종합건설 주식회사",
  "location":       "서울 마포구 공덕동 370-4 일대 (공덕 크로시티)",
  "project_name":   "공덕동 행복주택 및 지역편의시설 건립공사 중 원고 수행 습식공사",
  "appraisal_type": "T1_하자",
  "summary":        "습식공사 관련 하자 범위 및 보수비용 감정",
  "appraiser":      "[★ 감정인 성명]",
  "submit_date":    "[★ 제출일]"
}
─────────────────────────────────────────────────────────────────
"""
import shutil, zipfile, os, json, argparse, re

# ─── 템플릿 경로 (Claude Desktop 기준) ───────────────────────
TEMPLATE_HWPX = os.path.join(
    os.path.dirname(__file__),
    '01_감정보고서_하자템플릿.hwpx'
)

# ─── 기본 치환 매핑 생성 함수 ────────────────────────────────
def make_replacements(ci: dict) -> list:
    """case_info dict → (old, new) 치환 리스트 반환"""
    old_case_no    = '2025가단8263 손해배상(기)'
    old_plaintiff  = '주식회사 케이에스지스포텍'
    old_defendant  = '주식회사 태림이앤씨종합건설 외 1명'
    old_court      = '부산지방법원 동부지원 민사6단독'
    old_location   = '부산광역시 해운대구 좌동순환로 8번길 (지플렉스)'
    old_location2  = '부산광역시 해운대구 좌동 순환로 8번길 (지플렉스)'
    old_date       = '2026. 02. 27'
    old_appraiser  = '이  기  상   '
    old_appraiser2 = '이기상      '
    old_appraiser3 = '이기상'

    return [
        # 기본 사건 정보
        (old_case_no,            f"{ci['case_no']} {ci['case_name']}"),
        (old_case_no + ' ',      f"{ci['case_no']} {ci['case_name']}"),
        (old_plaintiff,          ci['plaintiff']),
        (old_defendant,          ci['defendant']),
        (old_court,              ci['court']),
        # 법원 단축형 (경과보고 표 내)
        ('부산지법',              ci['court'].split(' ')[0] if ' ' in ci['court'] else ci['court']),
        ('동부지원',              ''),
        # 위치
        (old_location,           ci.get('location', '[★ 감정목적물 주소 기재]')),
        (old_location2,          ci.get('location', '[★ 감정목적물 주소 기재]')),
        # 날짜 / 감정인
        (old_date,               ci.get('submit_date', '[★ 제출일 기재]')),
        (old_appraiser,          ci.get('appraiser', '[★ 감정인 성명]')),
        (old_appraiser2,         ci.get('appraiser', '[★ 감정인 성명]')),
        (old_appraiser3,         ci.get('appraiser', '[★ 감정인 성명]')),
        # 건축물 개요
        ('2023.04.14',           '[★ 사용승인일 확인 후 기재]'),
        # 경과보고 일자
        ('2025.11.25',           '[★ 감정기일]'),
        ('2026.01.14',           '[★ 현장조사 1차]'),
        ('2026.02.05',           '[★ 현장조사 2차]'),
        ('2026.01.15∼',         '[★ 작성기간 시작]'),
        ('2026.02.26',           '[★ 작성기간 종료]'),
        ('2026.02.27',           '[★ 제출일]'),
        # 감정시점
        ('소제기 시점인 2025년 5월 20일로 하였다.',
         '소제기 시점을 기준으로 하였다. [★ 소제기 시점 확인 후 기재]'),
        ('2025년 5월 조달청',
         '[★ 소제기 시점] 조달청'),
    ]


def build(case_json_path: str, out_path: str):
    """case_json → HWPX 파일 생성"""
    with open(case_json_path, 'r', encoding='utf-8') as f:
        ci = json.load(f)

    # 1) 템플릿 압축 해제
    tmp_dir = out_path + '_workdir'
    if os.path.exists(tmp_dir):
        shutil.rmtree(tmp_dir)
    os.makedirs(tmp_dir)
    with zipfile.ZipFile(TEMPLATE_HWPX, 'r') as zf:
        zf.extractall(tmp_dir)

    # 2) 치환 실행
    replacements = make_replacements(ci)
    for sec in ['section0.xml', 'section1.xml', 'section2.xml', 'section3.xml']:
        path = os.path.join(tmp_dir, 'Contents', sec)
        if not os.path.exists(path):
            continue
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        for old, new in replacements:
            if old:
                content = content.replace(old, new)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)

    # 3) 재패키징 — HWPX 필수 규칙:
    #    · mimetype 파일이 반드시 첫 번째, ZIP_STORED (무압축)
    #    · 이미지(BinData) 는 ZIP_STORED
    #    · XML 파일은 ZIP_DEFLATED
    #    이 규칙을 어기면 한글에서 파일이 깨져 보임
    compress_map = {}
    with zipfile.ZipFile(TEMPLATE_HWPX, 'r') as zt:
        for info in zt.infolist():
            compress_map[info.filename] = info.compress_type

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with zipfile.ZipFile(out_path, 'w') as zf:
        # mimetype 먼저, 무압축
        mime = os.path.join(tmp_dir, 'mimetype')
        if os.path.exists(mime):
            zf.write(mime, 'mimetype', compress_type=zipfile.ZIP_STORED)
        # 나머지 파일 — 원본 압축 방식 유지
        for root, dirs, files in os.walk(tmp_dir):
            for file in sorted(files):
                if file == 'mimetype':
                    continue
                abs_path = os.path.join(root, file)
                arc_name = os.path.relpath(abs_path, tmp_dir).replace(os.sep, '/')
                ct = compress_map.get(arc_name, zipfile.ZIP_DEFLATED)
                zf.write(abs_path, arc_name, compress_type=ct)

    # 4) 임시 폴더 정리
    shutil.rmtree(tmp_dir)
    size = os.path.getsize(out_path)
    print(f"✅ HWPX 생성 완료: {out_path} ({size/1024:.1f} KB)")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='HWPX 감정서 초안 생성')
    parser.add_argument('--case-json', required=True, help='사건정보 JSON 파일 경로')
    parser.add_argument('--out',       required=True, help='출력 HWPX 파일 경로')
    args = parser.parse_args()
    build(args.case_json, args.out)
