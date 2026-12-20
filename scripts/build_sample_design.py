"""docs/scenarios.md와 data/field_cases.csv에서 샘플 설계표를 만든다.

사용법:
    uv run python scripts/build_sample_design.py

출력:
    data/sample_design.csv   (UTF-8, BOM 없음)
    docs/sample_design.md    (생성 문서. 직접 고치지 말 것)

검증에 하나라도 실패하면 이유를 출력하고 파일을 하나도 쓰지 않은 채 종료 코드 1로 끝난다.
표준 라이브러리만 사용한다. 모든 숫자와 목록은 입력 파일에서 파싱·집계한다.
"""

import csv
import io
import hashlib
import re
import statistics
import struct
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS_MD = ROOT / "docs" / "scenarios.md"
FIELD_CASES_CSV = ROOT / "data" / "field_cases.csv"
OUT_CSV = ROOT / "data" / "sample_design.csv"
OUT_MD = ROOT / "docs" / "sample_design.md"
IMAGES_DIR = ROOT / "data" / "images"
COMPARE_CSV = ROOT / "data" / "extraction_compare.csv"

EXPECTED_COUNT = 19
INPUT_METHOD = "galaxy_scan"
BANK_FIELD = "(은행 확인란)"
WHOLE_DOC_FIELD = "(문서 전체)"
DIFFICULTY_ORDER = ["쉬움", "보통", "어려움"]
CSV_COLUMNS = ["doc_id", "scenario_id", "persona", "difficulty", "tags", "review_result", "input_method"]

FIELD_HEADER = ["칸", "구분", "라벨 필드명(초안)", "가정·근거"]
MEMO_HEADER = ["메모 코드", "뜻", "나오는 시나리오"]
SCENARIO_HEADER_HEAD = ["ID", "가상 인물", "난이도"]
SCENARIO_HEADER_LAST = "검토 결과"

A4_WIDTH_IN = 8.27
A4_HEIGHT_IN = 11.69
A4_300DPI_WIDTH_PX = 2481  # A4 가로 8.27in x 300dpi (반올림한 고정값)
BYTES_PER_MB = 1_000_000  # 이 문서의 MB는 10^6 bytes
COMPARE_COLUMNS = [
    "doc_id", "native_width", "native_height", "native_bytes",
    "render300_width", "render300_height", "render300_bytes",
]


class DesignError(Exception):
    """입력 파일 구조가 기대와 다를 때(파싱 단계) 던진다."""


@dataclass(frozen=True)
class FieldRow:
    cell_name: str  # 칸
    kind: str  # 구분
    field: str  # 라벨 필드명 ((추출 안 함)은 (은행 확인란)으로 바꿈)


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    persona: str
    difficulty: str
    review_result: str


@dataclass(frozen=True)
class MemoCode:
    code: str
    meaning: str
    scenarios: list  # 확정 시나리오 ID 목록(표에 적힌 순서)


@dataclass(frozen=True)
class Conditional:
    code: str
    scenario_id: str
    condition: str


# ---------------------------------------------------------------------------
# 마크다운 표 파싱
# ---------------------------------------------------------------------------

def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def find_table(text, header_matches, label):
    """header_matches(cells)가 True인 첫 헤더 행을 찾아 데이터 행(셀 목록)을 돌려준다."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not line.lstrip().startswith("|"):
            continue
        header = split_row(line)
        if not header_matches(header):
            continue
        rows = []
        j = i + 1
        if j < len(lines) and re.fullmatch(r"\|?[\s:\-|]+\|?", lines[j].strip()):
            j += 1
        while j < len(lines) and lines[j].lstrip().startswith("|"):
            cells = split_row(lines[j])
            if len(cells) != len(header):
                raise DesignError(f"{label} 표의 {j + 1}번째 줄 칸 수({len(cells)})가 헤더({len(header)})와 다름")
            rows.append(cells)
            j += 1
        return rows
    raise DesignError(f"{label} 표를 찾지 못함")


def parse_field_table(text):
    rows = find_table(text, lambda h: h == FIELD_HEADER, "필드")
    result = []
    for cells in rows:
        cell_name, kind, field = cells[0], cells[1], cells[2]
        if field == "(추출 안 함)":
            field = BANK_FIELD
        result.append(FieldRow(cell_name, kind, field))
    return result


def parse_scenario_table(text):
    rows = find_table(
        text,
        lambda h: h[:3] == SCENARIO_HEADER_HEAD and h[-1] == SCENARIO_HEADER_LAST,
        "시나리오",
    )
    return [Scenario(c[0], c[1], c[2], c[-1]) for c in rows]


def expand_item(item):
    """'S05' 또는 'S01~S03' -> ID 목록."""
    m = re.fullmatch(r"S(\d+)(?:~S(\d+))?", item)
    if not m:
        raise DesignError(f"시나리오 항목을 해석할 수 없음: {item!r}")
    start = int(m.group(1))
    end = int(m.group(2)) if m.group(2) else start
    if end < start:
        raise DesignError(f"범위가 거꾸로 됨: {item!r}")
    width = max(2, len(m.group(1)))
    return [f"S{n:0{width}d}" for n in range(start, end + 1)]


def split_top_level(cell):
    """괄호 밖의 쉼표로만 나눈다."""
    parts, depth, cur = [], 0, []
    for ch in cell:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur).strip())
    return [p for p in parts if p]


def parse_memo_cell(code, cell):
    """셀 하나 -> (확정 ID 목록, 조건부 [(ID, 조건)])."""
    if cell.strip() == "현재 없음":
        return [], []
    expected = None
    m = re.search(r"\s*\((\d+)장\)\s*$", cell)
    if m:
        expected = int(m.group(1))
        cell = cell[: m.start()]
    confirmed, conditional = [], []
    for item in split_top_level(cell):
        im = re.fullmatch(r"(\S+?)\s*\((.+)\)", item)
        if im:
            if re.fullmatch(r"\d+장", im.group(2)):
                raise DesignError(f"{code}: 개수 표기는 셀 맨 끝에만 올 수 있음: {item!r}")
            for sid in expand_item(im.group(1)):
                conditional.append((sid, im.group(2)))
        else:
            confirmed.extend(expand_item(item))
    if expected is not None and expected != len(confirmed):
        raise DesignError(f"{code}: 표기 개수 {expected}장과 펼친 개수 {len(confirmed)}장이 다름")
    return confirmed, conditional


def parse_memo_table(text):
    rows = find_table(text, lambda h: h == MEMO_HEADER, "메모 코드")
    memos, conditionals = [], []
    for code, meaning, cell in rows:
        confirmed, cond = parse_memo_cell(code, cell)
        memos.append(MemoCode(code, meaning, confirmed))
        conditionals.extend(Conditional(code, sid, c) for sid, c in cond)
    return memos, conditionals


# ---------------------------------------------------------------------------
# 본문 문장 파싱
# ---------------------------------------------------------------------------

def parse_review_sentence(text):
    m = re.search(r"일치\s*(\d+)장,\s*일부 다름\s*(\d+)장,\s*다시 씀\s*(\d+)장", text)
    if not m:
        raise DesignError("본문에서 '일치 N장, 일부 다름 N장, 다시 씀 N장' 문장을 찾지 못함")
    return {"일치": int(m.group(1)), "일부 다름": int(m.group(2)), "다시 씀": int(m.group(3))}


def parse_excluded(text):
    m = re.search(r"처음 계획의 (S\d+)\((.+?)\)는 제외했다", text)
    if not m:
        raise DesignError("본문에서 '처음 계획의 SNN(이름)는 제외했다' 문장을 찾지 못함")
    return m.group(1), m.group(2)


def parse_quality_review_sentence(text, scenario_id="S18"):
    """시나리오 섹션의 '검토 결과:' 줄에서 촬영 품질을 언급한 문장을 뽑는다."""
    m = re.search(rf"^###\s+{scenario_id}\..*?$(.*?)(?=^###\s|\Z)", text, re.S | re.M)
    if not m:
        raise DesignError(f"{scenario_id} 섹션을 찾지 못함")
    rm = re.search(r"^검토 결과:\s*(.+)$", m.group(1), re.M)
    if not rm:
        raise DesignError(f"{scenario_id} 섹션에서 '검토 결과:' 줄을 찾지 못함")
    for sentence in re.split(r"(?<=\.)\s+", rm.group(1).strip()):
        if "촬영 품질" in sentence:
            return sentence
    raise DesignError(f"{scenario_id} 검토 결과에 '촬영 품질' 문장이 없음")


def load_field_cases(path):
    text = Path(path).read_text(encoding="utf-8")
    reader = csv.DictReader(io.StringIO(text))
    need = {"scenario_id", "field", "code", "evidence"}
    if set(reader.fieldnames or []) != need:
        raise DesignError(f"{path} 열이 {sorted(need)}와 다름: {reader.fieldnames}")
    return [{k: (v or "").strip() for k, v in row.items()} for row in reader]


# ---------------------------------------------------------------------------
# 검증
# ---------------------------------------------------------------------------

def tags_by_scenario(scenarios, memos):
    """메모 코드 표 순서대로 시나리오별 태그 목록."""
    tags = {s.scenario_id: [] for s in scenarios}
    for memo in memos:
        for sid in memo.scenarios:
            if sid in tags and memo.code not in tags[sid]:
                tags[sid].append(memo.code)
    return tags


def validate(scenarios, memos, conditionals, field_rows, cases, review_counts, expected_count=EXPECTED_COUNT):
    errors = []
    ids = [s.scenario_id for s in scenarios]
    expected_ids = [f"S{n:02d}" for n in range(1, expected_count + 1)]
    if len(scenarios) != expected_count:
        errors.append(f"시나리오 표 행 수 {len(scenarios)} != {expected_count}")
    if ids != expected_ids:
        errors.append(f"시나리오 ID가 S01~S{expected_count:02d} 연속이 아님: {ids}")

    for s in scenarios:
        if s.difficulty not in DIFFICULTY_ORDER:
            errors.append(f"{s.scenario_id}: 알 수 없는 난이도 {s.difficulty!r}")

    id_set = set(ids)
    for memo in memos:
        for sid in memo.scenarios:
            if sid not in id_set:
                errors.append(f"메모 코드 {memo.code}: 시나리오 표에 없는 ID {sid}")
    for c in conditionals:
        if c.scenario_id not in id_set:
            errors.append(f"조건부 {c.code}: 시나리오 표에 없는 ID {c.scenario_id}")

    memo_codes = {m.code for m in memos}
    allowed_fields = {r.field for r in field_rows} | {BANK_FIELD, WHOLE_DOC_FIELD}
    for case in cases:
        if case["field"] not in allowed_fields:
            errors.append(f"field_cases: {case['scenario_id']} 알 수 없는 field {case['field']!r}")
        if case["scenario_id"] not in id_set:
            errors.append(f"field_cases: 시나리오 표에 없는 scenario_id {case['scenario_id']!r}")
        if case["code"] not in memo_codes:
            errors.append(f"field_cases: {case['scenario_id']} 메모 코드 표에 없는 code {case['code']!r}")

    tags = tags_by_scenario(scenarios, memos)
    case_codes = {sid: set() for sid in ids}
    for case in cases:
        if case["scenario_id"] in case_codes:
            case_codes[case["scenario_id"]].add(case["code"])
    for sid in ids:
        table = set(tags[sid])
        mapped = case_codes[sid]
        if table != mapped:
            only_table = sorted(table - mapped)
            only_cases = sorted(mapped - table)
            errors.append(
                f"{sid}: 태그 불일치 - 메모 코드 표에만 있음 {only_table}, field_cases에만 있음 {only_cases}"
            )

    actual = Counter(s.review_result for s in scenarios)
    for key in ("일치", "일부 다름", "다시 씀"):
        if actual.get(key, 0) != review_counts[key]:
            errors.append(f"검토 결과 '{key}': 본문 {review_counts[key]}장 != 표 {actual.get(key, 0)}장")
    for key in actual:
        if key not in review_counts:
            errors.append(f"검토 결과 '{key}'가 본문 문장에 없음 (표 {actual[key]}장)")
    return errors


# ---------------------------------------------------------------------------
# 출력
# ---------------------------------------------------------------------------

def build_rows(scenarios, tags):
    rows = []
    for s in scenarios:
        n = int(s.scenario_id[1:])
        rows.append({
            "doc_id": f"form_{n:03d}",
            "scenario_id": s.scenario_id,
            "persona": s.persona,
            "difficulty": s.difficulty,
            "tags": ";".join(tags[s.scenario_id]),
            "review_result": s.review_result,
            "input_method": INPUT_METHOD,
        })
    return rows


def render_csv(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def coverage(field_rows, cases):
    """필드별 [(시나리오, [코드...])] (시나리오 번호순, 코드는 field_cases 등장 순)."""
    ordered_fields = [r.field for r in field_rows] + [WHOLE_DOC_FIELD]
    result = {f: {} for f in ordered_fields}
    for case in cases:
        per_scenario = result[case["field"]].setdefault(case["scenario_id"], [])
        if case["code"] not in per_scenario:
            per_scenario.append(case["code"])
    return {f: sorted(d.items()) for f, d in result.items()}


def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    for r in rows:
        out.append("| " + " | ".join(r) + " |")
    return out


def render_md(scenarios, rows, field_rows, cases, conditionals, excluded, quality_sentence):
    lines = [
        "<!-- 이 문서는 scripts/build_sample_design.py가 docs/scenarios.md와 data/field_cases.csv에서 생성함. 직접 고치지 말 것 -->",
        "",
        "# 샘플 설계",
        "",
        "## 1. 요약",
        "",
    ]
    lines += md_table(CSV_COLUMNS, [[r[c] for c in CSV_COLUMNS] for r in rows])

    # 2. 난이도 분포
    diff = Counter(s.difficulty for s in scenarios)
    lines += ["", "## 2. 난이도 분포", ""]
    lines += md_table(["난이도", "개수"], [[d, str(diff.get(d, 0))] for d in DIFFICULTY_ORDER] + [["합계", str(sum(diff.values()))]])

    # 3. 필드별 커버리지
    cov = coverage(field_rows, cases)
    meta = {r.field: (r.cell_name, r.kind) for r in field_rows}
    meta[WHOLE_DOC_FIELD] = ("-", "-")
    lines += ["", "## 3. 필드별 커버리지", ""]
    table_rows, zero = [], []
    for field, items in cov.items():
        cell_name, kind = meta[field]
        if items:
            desc = ", ".join(f"{sid}({'/'.join(codes)})" for sid, codes in items)
            count = str(len(items))
        else:
            desc, count = "-", "0 ⚠️"
            zero.append(field)
        table_rows.append([field, cell_name, kind, desc, count])
    lines += md_table(["필드", "칸 이름", "구분", "어려운 사례 시나리오(코드)", "시나리오 수"], table_rows)
    lines += [
        "",
        "주: 어려운 사례 = data/field_cases.csv에 메모 코드가 달린 경우. 코드 없이 정답 예시에서 언급만 된 주의점"
        "(S02 mail_to null, S07 mail_to 모순, S09 tel_home 위치 기준 등)은 포함하지 않음.",
        "",
        "커버리지 0 필드: " + (", ".join(zero) if zero else "없음"),
    ]
    if zero:
        lines += ["", "### 결정 필요: 커버리지 0 필드를 채울지(시나리오 추가) 한계로 둘지", ""]
        lines += [f"- [ ] {f}: 채움 / 한계로 둠" for f in zero]

    # 4. 조건부 보류 태그
    lines += ["", "## 4. 조건부 보류 태그", ""]
    if conditionals:
        lines += [f"- {c.scenario_id} {c.code}: {c.condition}" for c in conditionals]
        lines += ["", "위 항목은 tags에 넣지 않았다. 종이 확인 후 결정."]
    else:
        lines += ["조건부 보류 항목 없음."]

    # 5. 제외한 시나리오
    ex_id, ex_name = excluded
    lines += ["", "## 5. 제외한 시나리오", ""]
    lines += md_table(["시나리오", "가상 인물", "이유"], [[f"{ex_id}(처음 계획)", ex_name, ""]])

    # 6. 한계
    methods = Counter(r["input_method"] for r in rows)
    lines += ["", "## 6. 한계", ""]
    lines += [
        f"- 표본 수: {len(rows)}장(서식 1종).",
        "- 난이도 치우침: " + " / ".join(f"{d} {diff.get(d, 0)}" for d in DIFFICULTY_ORDER) + ".",
    ]
    if len(methods) == 1:
        (method, n), = methods.items()
        lines.append(
            f"- 이미지 품질 사례 없음: input_method가 모두 {method}({n}장)이라 기울기·그림자 같은 촬영 품질 사례가 없음. "
            f"근거(docs/scenarios.md S18 검토 결과): \"{quality_sentence}\""
        )
    else:
        lines.append(
            "- 이미지 품질 사례: input_method 구성 " + ", ".join(f"{m} {n}장" for m, n in methods.items())
            + f". 근거(docs/scenarios.md S18 검토 결과): \"{quality_sentence}\""
        )
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# 7. 이미지 저장 방식과 해상도
# ---------------------------------------------------------------------------

def read_png_size(path):
    """PNG IHDR에서 (가로 px, 세로 px)를 읽는다."""
    with open(path, "rb") as f:
        head = f.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        raise DesignError(f"PNG 헤더를 읽을 수 없음: {path}")
    return struct.unpack(">II", head[16:24])


def load_compare_csv(path):
    text = Path(path).read_text(encoding="utf-8")
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != COMPARE_COLUMNS:
        raise DesignError(f"{path} 열이 {COMPARE_COLUMNS}와 다름: {reader.fieldnames}")
    result = {}
    for row in reader:
        try:
            result[row["doc_id"]] = {k: int(v) for k, v in row.items() if k != "doc_id"}
        except ValueError as e:
            raise DesignError(f"{path} {row['doc_id']}: 숫자가 아닌 값 ({e})") from e
    return result


def _range(values, fmt):
    lo, hi = min(values), max(values)
    return f"{fmt(lo)}~{fmt(hi)}"


def _min_med_max(values, fmt):
    return fmt(min(values)), fmt(statistics.median(values)), fmt(max(values))


def build_image_section(doc_ids, images_dir, compare_csv):
    """섹션 7 줄 목록과 오류 목록을 돌려준다. 오류가 있으면 줄 목록은 None."""
    images_dir = Path(images_dir)
    compare = load_compare_csv(compare_csv)
    errors = []

    infos = []  # (doc_id, w, h, bytes, sha12)
    for doc_id in doc_ids:
        path = images_dir / f"{doc_id}.png"
        if not path.is_file():
            errors.append(f"이미지 파일 없음: {path}")
            continue
        data = path.read_bytes()
        w, h = read_png_size(path)
        infos.append((doc_id, w, h, len(data), hashlib.sha256(data).hexdigest()[:12]))
    if errors:
        return None, errors

    extra = sorted(set(compare) - set(doc_ids))
    if extra:
        errors.append(f"extraction_compare.csv에만 있는 doc_id: {extra}")
    matched = 0
    for doc_id, w, h, nbytes, _ in infos:
        rec = compare.get(doc_id)
        if rec is None:
            errors.append(f"extraction_compare.csv에 {doc_id} 없음")
            continue
        bad = [
            f"{name} 기록 {rec[key]} != 실제 {actual}"
            for name, key, actual in (
                ("가로", "native_width", w), ("세로", "native_height", h), ("bytes", "native_bytes", nbytes),
            )
            if rec[key] != actual
        ]
        if bad:
            errors.append(f"{doc_id}: " + ", ".join(bad))
        else:
            matched += 1
    if errors:
        return None, errors

    n = len(infos)
    total_bytes = sum(i[3] for i in infos)
    widths = [i[1] for i in infos]
    dpi_w = [i[1] / A4_WIDTH_IN for i in infos]
    dpi_h = [i[2] / A4_HEIGHT_IN for i in infos]
    ratios = [i[2] / i[1] for i in infos]
    a4_ratio = A4_HEIGHT_IN / A4_WIDTH_IN
    f1 = lambda v: f"{v:.1f}"  # noqa: E731
    f2 = lambda v: f"{v:.2f}"  # noqa: E731
    f3 = lambda v: f"{v:.3f}"  # noqa: E731

    lines = [
        "## 7. 이미지 저장 방식과 해상도",
        "",
        "### 7.1 저장 방식(A안)",
        "",
        "- 방식: PDF 각 페이지의 내장 이미지(PNG, FlateDecode)를 재인코딩 없이 원본 바이트 그대로 저장. "
        "생성: scripts/pdf_to_images.py convert --map data/page_scenario_map.csv",
        f"- 파일 수: {n}개, 합계 용량: {total_bytes:,} bytes ({total_bytes / BYTES_PER_MB:.2f} MB, 1 MB = {BYTES_PER_MB:,} bytes) (data/images 기준)",
        "",
        "### 7.2 쪽별 해상도",
        "",
    ]
    lines += md_table(
        ["doc_id", "가로 px", "세로 px", f"A4 가로 기준 dpi (가로 px ÷ {A4_WIDTH_IN})",
         f"A4 세로 기준 dpi (세로 px ÷ {A4_HEIGHT_IN})", "세로/가로 비율", "파일 bytes", "sha256 앞 12자"],
        [
            [doc_id, str(w), str(h), f1(w / A4_WIDTH_IN), f1(h / A4_HEIGHT_IN), f3(h / w), str(nbytes), sha]
            for doc_id, w, h, nbytes, sha in infos
        ],
    )
    lo, med, hi = _min_med_max(dpi_w, f1)
    lines += ["", f"- 가로 dpi 최소/중앙값/최대: {lo} / {med} / {hi}"]
    lo, med, hi = _min_med_max(dpi_h, f1)
    lines += [f"- 세로 dpi 최소/중앙값/최대: {lo} / {med} / {hi}"]
    lines += [
        f"- 세로/가로 비율 최소/최대: {f3(min(ratios))} / {f3(max(ratios))}",
        f"- A4 비율({A4_HEIGHT_IN}/{A4_WIDTH_IN}): {f3(a4_ratio)}",
        f"- 가장 큰 가로 px / 가장 작은 가로 px: {f2(max(widths) / min(widths))}배 ({max(widths)} / {min(widths)})",
        "",
        "주: PDF 메타데이터의 dpi(이미지 96, 페이지 기준 72)가 아니라 픽셀 수로 계산. "
        "원본 종이가 A4이고 이미지가 종이 전체를 담았다는 가정이며, "
        f"비율이 쪽마다 달라({f3(min(ratios))}~{f3(max(ratios))}) 스캔 앱의 자르기 범위가 다를 수 있음. "
        "실제 종이 크기와 잘림 여부는 확인 안 됨.",
        "",
        "### 7.3 저장 방식 비교",
        "",
    ]
    rec = [compare[i[0]] for i in infos]
    a_total = sum(r["native_bytes"] for r in rec)
    b_total = sum(r["render300_bytes"] for r in rec)
    pix_ratio = [r["render300_width"] / r["native_width"] for r in rec]
    lines += md_table(
        ["방식", "가로 px 범위", "합계 용량(MB)", "원본 대비 용량 배율"],
        [
            ["A. 원본 추출(채택)", _range([r["native_width"] for r in rec], str),
             f"{a_total / BYTES_PER_MB:.2f}", f2(a_total / a_total)],
            ["B. PDF 기준 300dpi 렌더링(PNG)", _range([r["render300_width"] for r in rec], str),
             f"{b_total / BYTES_PER_MB:.2f}", f2(b_total / a_total)],
        ],
    )
    enlarge = [A4_300DPI_WIDTH_PX / w for w in widths]
    lines += [
        "",
        f"- B의 픽셀 배율(render300_width/native_width) 최소~최대: {_range(pix_ratio, f2)}배",
        f"- 검증: 기록과 실제 파일 일치({matched}/{n})",
        "",
        "주: B의 300dpi는 PDF 페이지 크기(1px=1pt, 72dpi) 기준이라 종이 기준으로는 300dpi를 훨씬 넘는 확대이며, "
        "새로운 정보는 생기지 않음. 측정: 2026-12-20, data/extraction_compare.csv.",
        "",
        "검토했지만 버린 안:",
        "",
        "- C. 원본 저장 + OCR 직전 크기 조정: 원본은 그대로 두고 OCR(글자 인식)에 넣기 직전에만 크기를 바꾸는 안. 이번에는 채택하지 않음.",
        f"- D. A4 300dpi(가로 {A4_300DPI_WIDTH_PX}px)로 통일 확대: 확대 배율 {_range(enlarge, f2)}배 "
        f"({A4_300DPI_WIDTH_PX}/가로 px 최소~최대). 쪽마다 배율이 달라지고 새로운 정보는 생기지 않음.",
        "",
        "### 7.4 판단 기준",
        "",
        "- 판단 기준(사용자 작성): ",
    ]
    return lines, []


# ---------------------------------------------------------------------------
# 진입점
# ---------------------------------------------------------------------------

def build(scenarios_text, cases):
    """검증하고 (csv 문자열, md 문자열, 오류 목록)을 돌려준다. 오류가 있으면 문자열은 None."""
    field_rows = parse_field_table(scenarios_text)
    scenarios = parse_scenario_table(scenarios_text)
    memos, conditionals = parse_memo_table(scenarios_text)
    review_counts = parse_review_sentence(scenarios_text)
    excluded = parse_excluded(scenarios_text)
    quality_sentence = parse_quality_review_sentence(scenarios_text)

    errors = validate(scenarios, memos, conditionals, field_rows, cases, review_counts)
    if errors:
        return None, None, errors
    tags = tags_by_scenario(scenarios, memos)
    rows = build_rows(scenarios, tags)
    md = render_md(scenarios, rows, field_rows, cases, conditionals, excluded, quality_sentence)
    return render_csv(rows), md, []


def main(argv=None):
    try:
        text = SCENARIOS_MD.read_text(encoding="utf-8")
        cases = load_field_cases(FIELD_CASES_CSV)
        csv_text, md_text, errors = build(text, cases)
        if not errors:
            doc_ids = [r["doc_id"] for r in csv.DictReader(io.StringIO(csv_text))]
            section, errors = build_image_section(doc_ids, IMAGES_DIR, COMPARE_CSV)
            if not errors:
                md_text = md_text + "\n" + "\n".join(section) + "\n"
    except (DesignError, OSError) as e:
        print(f"오류: {e}", file=sys.stderr)
        return 1
    if errors:
        print(f"검증 실패 {len(errors)}건 (파일을 쓰지 않음):", file=sys.stderr)
        for e in errors:
            print(f"- {e}", file=sys.stderr)
        return 1
    OUT_CSV.write_text(csv_text, encoding="utf-8", newline="")
    OUT_MD.write_text(md_text, encoding="utf-8", newline="")
    print(f"작성: {OUT_CSV.relative_to(ROOT)}, {OUT_MD.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
