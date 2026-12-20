import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_sample_design.py"
spec = importlib.util.spec_from_file_location("build_sample_design", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def fake_md(memo_rows=None, review="일치 1장, 일부 다름 1장, 다시 씀 1장"):
    if memo_rows is None:
        memo_rows = [
            "| MISSING_REQUIRED | 필수 누락 | S02 |",
            "| SIGN_POSITION | 서명 위치 | S01~S03 (3장) |",
            "| TYPO_SUSPECTED | 오타 | S02 (종이에 .con으로 썼을 때) |",
            "| ILLEGIBLE | 판독 불가 | 현재 없음 |",
        ]
    return "\n".join([
        "# 가짜",
        f"스캔본 3장을 대조한 결과 {review}이다. 처음 계획의 S04(최민준)는 제외했다.",
        "",
        "| 칸 | 구분 | 라벨 필드명(초안) | 가정·근거 |",
        "|---|---|---|---|",
        "| 성명 | 필수 | name | x |",
        "| 인/서명 – 하단 | 필수 | seal_bottom | x |",
        "| 은행 확인란(담당·결재) | 작성 금지 | (추출 안 함) | y |",
        "",
        "| ID | 가상 인물 | 난이도 | 핵심 | 학습 | 검토 결과 |",
        "|---|---|---|---|---|---|",
        "| S01 | 가나 | 쉬움 | a | b | 일치 |",
        "| S02 | 다라 | 보통 | a | b | 일부 다름 |",
        "| S03 | 마바 | 어려움 | a | b | 다시 씀 |",
        "",
        "### S18. 마바 · 어려움",
        "",
        "검토 결과: 다시 씀. 촬영 품질은 스캔 과정에서 사라졌다. 대신 다른 것이 있다.",
        "",
        "| 메모 코드 | 뜻 | 나오는 시나리오 |",
        "|---|---|---|",
        *memo_rows,
        "",
    ])


def cases(*triples):
    return [
        {"scenario_id": s, "field": f, "code": c, "evidence": ""}
        for s, f, c in triples
    ]


GOOD_CASES = cases(
    ("S01", "seal_bottom", "SIGN_POSITION"),
    ("S02", "name", "MISSING_REQUIRED"),
    ("S02", "seal_bottom", "SIGN_POSITION"),
    ("S03", "(은행 확인란)", "SIGN_POSITION"),
)


def parse_all(text):
    memos, conds = mod.parse_memo_table(text)
    return (
        mod.parse_field_table(text),
        mod.parse_scenario_table(text),
        memos,
        conds,
    )


def test_range_expansion_and_no_items():
    memos, _ = mod.parse_memo_table(fake_md())
    by_code = {m.code: m.scenarios for m in memos}
    assert by_code["SIGN_POSITION"] == ["S01", "S02", "S03"]
    assert by_code["ILLEGIBLE"] == []
    assert [m.code for m in memos] == ["MISSING_REQUIRED", "SIGN_POSITION", "TYPO_SUSPECTED", "ILLEGIBLE"]


def test_conditional_is_separated_from_tags():
    text = fake_md()
    fields, scenarios, memos, conds = parse_all(text)
    assert [(c.code, c.scenario_id, c.condition) for c in conds] == [
        ("TYPO_SUSPECTED", "S02", "종이에 .con으로 썼을 때")
    ]
    by_code = {m.code: m.scenarios for m in memos}
    assert by_code["TYPO_SUSPECTED"] == []
    tags = mod.tags_by_scenario(scenarios, memos)
    assert tags["S02"] == ["MISSING_REQUIRED", "SIGN_POSITION"]
    assert tags["S01"] == ["SIGN_POSITION"]


def test_bank_field_name_replaced():
    fields = mod.parse_field_table(fake_md())
    assert [f.field for f in fields] == ["name", "seal_bottom", "(은행 확인란)"]


def test_paren_count_mismatch_raises():
    bad = fake_md(memo_rows=["| SIGN_POSITION | 서명 | S01~S03 (4장) |"])
    with pytest.raises(mod.DesignError, match="4장"):
        mod.parse_memo_table(bad)


def validate(text, case_list, expected_count=3):
    fields, scenarios, memos, conds = parse_all(text)
    return mod.validate(
        scenarios, memos, conds, fields, case_list,
        mod.parse_review_sentence(text), expected_count=expected_count,
    )


def test_valid_input_has_no_errors():
    assert validate(fake_md(), GOOD_CASES) == []


def test_tags_vs_field_cases_mismatch_reported():
    bad = cases(
        ("S01", "seal_bottom", "SIGN_POSITION"),
        ("S02", "name", "MISSING_REQUIRED"),  # S02 SIGN_POSITION 누락
        ("S03", "(은행 확인란)", "SIGN_POSITION"),
        ("S03", "name", "MISSING_REQUIRED"),  # S03에 표에 없는 코드
    )
    errors = validate(fake_md(), bad)
    joined = "\n".join(errors)
    assert "S02" in joined and "SIGN_POSITION" in joined
    assert "S03" in joined and "MISSING_REQUIRED" in joined


def test_conditional_code_in_field_cases_is_mismatch():
    extra = GOOD_CASES + cases(("S02", "email", "TYPO_SUSPECTED"))
    errors = validate(fake_md(), extra)
    assert any("S02" in e and "TYPO_SUSPECTED" in e for e in errors)


def test_unknown_field_reported():
    errors = validate(fake_md(), GOOD_CASES + cases(("S01", "nope", "SIGN_POSITION")))
    assert any("nope" in e for e in errors)


def test_review_count_mismatch_reported():
    errors = validate(fake_md(review="일치 2장, 일부 다름 1장, 다시 씀 0장"), GOOD_CASES)
    assert any("일치" in e for e in errors)
    assert any("다시 씀" in e for e in errors)


def test_row_count_and_sequence_checked():
    assert any("행 수" in e for e in validate(fake_md(), GOOD_CASES, expected_count=19))


def test_excluded_and_quality_sentence():
    text = fake_md()
    assert mod.parse_excluded(text) == ("S04", "최민준")
    assert mod.parse_quality_review_sentence(text) == "촬영 품질은 스캔 과정에서 사라졌다."


def test_build_returns_no_output_on_validation_error():
    # 가짜 표는 3행이라 기본 기대값(19)과 달라 검증 실패 -> 산출물 없음
    csv_text, md_text, errors = mod.build(fake_md(), GOOD_CASES)
    assert csv_text is None and md_text is None
    assert any("행 수" in e for e in errors)


def test_render_csv_and_md_for_small_input():
    text = fake_md()
    fields, scenarios, memos, conds = parse_all(text)
    tags = mod.tags_by_scenario(scenarios, memos)
    rows = mod.build_rows(scenarios, tags)
    csv_text = mod.render_csv(rows)
    lines = csv_text.splitlines()
    assert lines[0] == "doc_id,scenario_id,persona,difficulty,tags,review_result,input_method"
    assert lines[2] == "form_002,S02,다라,보통,MISSING_REQUIRED;SIGN_POSITION,일부 다름,galaxy_scan"
    assert not csv_text.startswith("﻿")

    md = mod.render_md(
        scenarios, rows, fields, GOOD_CASES, conds,
        mod.parse_excluded(text), mod.parse_quality_review_sentence(text),
    )
    assert md.startswith("<!-- 이 문서는 scripts/build_sample_design.py가")
    assert "| name | 성명 | 필수 | S02(MISSING_REQUIRED) | 1 |" in md
    assert "| (은행 확인란) | 은행 확인란(담당·결재) | 작성 금지 | S03(SIGN_POSITION) | 1 |" in md
    assert "| (문서 전체) | - | - | - | 0 ⚠️ |" in md
    assert "| seal_bottom | 인/서명 – 하단 | 필수 | S01(SIGN_POSITION), S02(SIGN_POSITION) | 2 |" in md
    assert "커버리지 0 필드: (문서 전체)" in md
    assert "- [ ] (문서 전체): 채움 / 한계로 둠" in md
    assert "- S02 TYPO_SUSPECTED: 종이에 .con으로 썼을 때" in md
    assert "| S04(처음 계획) | 최민준 |  |" in md
    assert "쉬움 1 / 보통 1 / 어려움 1" in md


# ---------------------------------------------------------------------------
# 섹션 7: 이미지 저장 방식과 해상도
# ---------------------------------------------------------------------------

def make_png(path, width, height):
    import pymupdf

    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, width, height), False)
    pix.clear_with(255)
    pix.save(str(path))


COMPARE_HEADER = "doc_id,native_width,native_height,native_bytes,render300_width,render300_height,render300_bytes"


def image_fixture(tmp_path, compare_overrides=None):
    sizes = {"form_001": (827, 1169), "form_002": (1654, 2338)}
    for doc_id, (w, h) in sizes.items():
        make_png(tmp_path / f"{doc_id}.png", w, h)
    lines = [COMPARE_HEADER]
    for doc_id, (w, h) in sizes.items():
        nbytes = (tmp_path / f"{doc_id}.png").stat().st_size
        vals = {"w": w, "h": h, "b": nbytes}
        vals.update((compare_overrides or {}).get(doc_id, {}))
        lines.append(f"{doc_id},{vals['w']},{vals['h']},{vals['b']},{vals['w'] * 4},{vals['h'] * 4},{vals['b'] * 3}")
    compare = tmp_path / "extraction_compare.csv"
    compare.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return compare


def test_image_section_dpi_values(tmp_path):
    compare = image_fixture(tmp_path)
    lines, errors = mod.build_image_section(["form_001", "form_002"], tmp_path, compare)
    assert errors == []
    text = "\n".join(lines)
    assert "| form_001 | 827 | 1169 | 100.0 | 100.0 | 1.414 |" in text
    assert "| form_002 | 1654 | 2338 | 200.0 | 200.0 | 1.414 |" in text
    assert "- 가로 dpi 최소/중앙값/최대: 100.0 / 150.0 / 200.0" in text
    assert "- A4 비율(11.69/8.27): 1.414" in text
    assert "2.00배 (1654 / 827)" in text
    assert "B의 픽셀 배율(render300_width/native_width) 최소~최대: 4.00~4.00배" in text
    assert "기록과 실제 파일 일치(2/2)" in text
    assert "- 판단 기준(사용자 작성): " in text


def test_image_section_mismatch_is_error(tmp_path):
    compare = image_fixture(tmp_path, {"form_002": {"w": 1655}})
    lines, errors = mod.build_image_section(["form_001", "form_002"], tmp_path, compare)
    assert lines is None
    assert len(errors) == 1
    assert "form_002" in errors[0] and "1655" in errors[0] and "1654" in errors[0]


def test_image_section_bytes_mismatch_is_error(tmp_path):
    compare = image_fixture(tmp_path, {"form_001": {"b": 1}})
    lines, errors = mod.build_image_section(["form_001", "form_002"], tmp_path, compare)
    assert lines is None and any("form_001" in e and "bytes" in e for e in errors)


def test_image_section_missing_file_is_error(tmp_path):
    compare = image_fixture(tmp_path)
    (tmp_path / "form_002.png").unlink()
    lines, errors = mod.build_image_section(["form_001", "form_002"], tmp_path, compare)
    assert lines is None and any("form_002" in e for e in errors)
