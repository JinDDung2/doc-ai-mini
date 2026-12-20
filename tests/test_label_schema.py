import copy
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


vl = _load("validate_labels")
nl = _load("new_label")

DOC = "form_001"  # data/images/form_001.png 는 실제로 있다


def write(tmp_path, data, name=None):
    p = tmp_path / (name or f"{data['doc_id']}.json")
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return p


def errors_of(tmp_path, data, name=None):
    return vl.validate_file(write(tmp_path, data, name))


def has_error(errs, *needles):
    return any(all(n in e for n in needles) for e in errs)


def filled_label(doc_id=DOC):
    """schema.md 5절 형식의 filled 라벨. 모든 필드가 채워진 경우."""
    d = nl.build_template(doc_id)
    f = d["fields"]

    def rn(raw, norm):
        return {"status": "filled", "raw": raw, "normalized": norm, "memo": [], "candidates": []}

    def val(v):
        return {"status": "filled", "value": v, "memo": [], "candidates": []}

    f["write_date"] = rn("2026년 12월 20일", "2026-12-20")
    f["name"] = val("김가상")
    f["name_en"] = rn("Kim Ga Sang", "KIM GA SANG")
    f["seal_top"] = val({"present": True, "kind": "seal", "position": "in_box"})
    f["birth_date"] = rn("93.7.14", "1993-07-14")
    f["addr_home"] = rn("서울시 송파구 가상로 88, 1502호",
                        {"base": "서울특별시 송파구 가상로 88", "detail": "1502호"})
    f["addr_work"] = rn("가상건설(주) 현장사무소, 강원도 춘천시 가상길 3",
                        {"base": "강원특별자치도 춘천시 가상길 3", "detail": None, "workplace": "가상건설(주) 현장사무소"})
    f["tel_home"] = rn("0201234567", "02-0123-4567")
    f["tel_work"] = rn("033-123-4567", "033-123-4567")
    f["mobile"] = rn("010-0312-4821", "010-0312-4821")
    f["email"] = val("gasang@example.com")
    f["job"] = {"status": "filled", "value": ["other"], "detail": "프리랜서 디자이너",
                "marks": [{"option": "other", "mark": "check", "cancelled": False, "in_box": True}],
                "memo": [], "candidates": []}
    f["sms_consent"] = {"status": "filled", "value": "거절",
                        "marks": [{"option": "수신", "mark": "x", "cancelled": True, "in_box": True},
                                  {"option": "거절", "mark": "check", "cancelled": False, "in_box": True}],
                        "memo": [], "candidates": []}
    f["mail_to"] = {"status": "filled", "value": "work",
                    "marks": [{"option": "work", "mark": "circle", "cancelled": False, "in_box": True}],
                    "memo": [], "candidates": []}
    f["applicant_name"] = val("김가상")
    f["seal_bottom"] = {"status": "filled", "value": {"present": True, "kind": "sign", "position": "on_label"},
                        "memo": ["SIGN_POSITION"], "candidates": []}
    return d


# ---------- 통과 ----------

def test_template_passes(tmp_path):
    assert errors_of(tmp_path, nl.build_template(DOC)) == []


def test_new_label_cli_creates_valid_file_and_refuses_overwrite(tmp_path, capsys):
    out = tmp_path / "labels"
    assert nl.main([DOC, "--out", str(out), "--labeler", "ai_test"]) == 0
    target = out / f"{DOC}.json"
    data = json.loads(target.read_text(encoding="utf-8"))
    assert data["labeler"] == "ai_test"
    assert data["labeled_at"].endswith("+09:00")
    assert data["schema_version"] == "v0.1" and data["guide_version"] == "v1.0"
    assert vl.validate_file(target) == []
    before = target.read_text(encoding="utf-8")
    assert nl.main([DOC, "--out", str(out)]) == 1
    assert target.read_text(encoding="utf-8") == before


def test_template_statuses_follow_kind():
    f = nl.build_template(DOC)["fields"]
    assert f["name"]["status"] == "missing_required"
    assert f["email"]["status"] == "empty_optional"
    assert f["mail_to"]["status"] == "empty_optional"
    assert f["tel_home"]["status"] == "missing_required"
    assert len(f) == 16 and "bank_area" not in f


def test_filled_label_passes(tmp_path):
    assert errors_of(tmp_path, filled_label()) == []


def test_ambiguous_with_candidates_passes(tmp_path):
    d = filled_label()
    d["fields"]["birth_date"]["status"] = "ambiguous"
    d["fields"]["birth_date"]["candidates"] = [{"raw": "93.14.7", "normalized": "1993-07-14"}]
    assert errors_of(tmp_path, d) == []


def test_cancelled_only_marks_on_empty_field_passes(tmp_path):
    d = nl.build_template(DOC)
    d["fields"]["sms_consent"]["marks"] = [{"option": "수신", "mark": "x", "cancelled": True, "in_box": True}]
    assert errors_of(tmp_path, d) == []


def test_group_partially_filled_passes(tmp_path):
    d = filled_label()
    d["fields"]["tel_home"].update(status="empty_optional", raw=None, normalized=None)
    d["fields"]["tel_work"].update(status="empty_optional", raw=None, normalized=None)
    assert errors_of(tmp_path, d) == []


def test_directory_summary_and_exit_code(tmp_path, capsys):
    write(tmp_path, nl.build_template(DOC))
    bad = nl.build_template("form_002")
    bad["fields"]["name"]["status"] = "oops"
    write(tmp_path, bad)
    assert vl.main([str(tmp_path)]) == 1
    assert "검사 2개 / 통과 1개 / 오류 1개" in capsys.readouterr().out
    assert vl.main([str(tmp_path / "form_001.json")]) == 0


def test_empty_folder_is_ok(tmp_path, capsys):
    assert vl.main([str(tmp_path)]) == 0
    assert "검사 0개 / 통과 0개 / 오류 0개" in capsys.readouterr().out


# ---------- 실패: 형태 ----------

def test_missing_field_fails(tmp_path):
    d = filled_label()
    del d["fields"]["email"]
    assert has_error(errors_of(tmp_path, d), "email")


def test_extra_field_fails(tmp_path):
    d = filled_label()
    d["fields"]["bank_area"] = d["fields"]["email"]
    assert errors_of(tmp_path, d)


def test_bad_status_fails(tmp_path):
    d = filled_label()
    d["fields"]["name"]["status"] = "done"
    assert has_error(errors_of(tmp_path, d), "fields.name.status")


def test_bad_birth_normalized_fails(tmp_path):
    d = filled_label()
    d["fields"]["birth_date"]["normalized"] = "930714"
    assert has_error(errors_of(tmp_path, d), "fields.birth_date.normalized")


def test_nonexistent_calendar_date_fails(tmp_path):
    d = filled_label()
    d["fields"]["write_date"]["normalized"] = "2026-02-30"
    assert has_error(errors_of(tmp_path, d), "실제로 없는 날짜")


def test_bad_tel_and_name_en_fail(tmp_path):
    d = filled_label()
    d["fields"]["mobile"]["normalized"] = "01003124821"
    d["fields"]["name_en"]["normalized"] = "Kim Ga Sang"
    errs = errors_of(tmp_path, d)
    assert has_error(errs, "mobile") and has_error(errs, "name_en")


def test_labeled_at_without_timezone_fails(tmp_path):
    d = filled_label()
    d["labeled_at"] = "2026-12-20T16:30:00"
    assert has_error(errors_of(tmp_path, d), "labeled_at")


def test_bad_labeler_fails(tmp_path):
    d = filled_label()
    d["labeler"] = "bob"
    assert has_error(errors_of(tmp_path, d), "labeler")


# ---------- 실패: 규칙 ----------

def test_empty_status_with_value_fails(tmp_path):
    d = filled_label()
    d["fields"]["email"]["status"] = "empty_optional"  # 값은 그대로
    assert has_error(errors_of(tmp_path, d), "fields.email", "빈칸 구조")


def test_empty_seal_with_present_true_fails(tmp_path):
    d = filled_label()
    d["fields"]["seal_top"]["status"] = "missing_required"
    assert has_error(errors_of(tmp_path, d), "fields.seal_top", "빈칸 구조")


def test_empty_job_with_codes_fails(tmp_path):
    d = filled_label()
    d["fields"]["job"]["status"] = "missing_required"
    assert has_error(errors_of(tmp_path, d), "fields.job", "빈칸 구조")


def test_empty_mail_to_must_be_none(tmp_path):
    d = filled_label()
    d["fields"]["mail_to"]["status"] = "empty_optional"
    assert has_error(errors_of(tmp_path, d), "fields.mail_to", "빈칸 구조")


@pytest.mark.parametrize("status", ["filled", "ambiguous"])
def test_filled_status_with_blank_value_fails(tmp_path, status):
    d = nl.build_template(DOC)
    d["fields"]["name"]["status"] = status
    d["fields"]["job"]["status"] = status
    d["fields"]["seal_top"]["status"] = status
    errs = errors_of(tmp_path, d)
    for n in ("name", "job", "seal_top"):
        assert has_error(errs, f"fields.{n}", "값이 비어 있다")


def test_candidates_on_non_ambiguous_fails(tmp_path):
    d = filled_label()
    d["fields"]["name"]["candidates"] = ["김가상"]
    assert has_error(errors_of(tmp_path, d), "fields.name", "candidates")


def test_job_detail_without_other_fails(tmp_path):
    d = filled_label()
    d["fields"]["job"]["value"] = ["salaried"]  # detail은 그대로 "프리랜서 디자이너"
    assert has_error(errors_of(tmp_path, d), "fields.job", "detail")


def test_group_all_empty_must_be_missing_required(tmp_path):
    d = nl.build_template(DOC)
    d["fields"]["tel_home"]["status"] = "empty_optional"
    assert has_error(errors_of(tmp_path, d), "fields.tel_home", "missing_required")


def test_group_with_filled_requires_empty_optional(tmp_path):
    d = filled_label()
    d["fields"]["tel_home"].update(status="missing_required", raw=None, normalized=None)
    assert has_error(errors_of(tmp_path, d), "fields.tel_home", "empty_optional")


def test_required_optional_status_mismatch_fails(tmp_path):
    d = nl.build_template(DOC)
    d["fields"]["name"]["status"] = "empty_optional"
    d["fields"]["email"]["status"] = "missing_required"
    errs = errors_of(tmp_path, d)
    assert has_error(errs, "fields.name") and has_error(errs, "fields.email")


def test_filename_doc_id_mismatch_fails(tmp_path):
    d = filled_label("form_001")
    assert has_error(errors_of(tmp_path, d, name="form_002.json"), "doc_id")


def test_image_mismatch_and_missing_fail(tmp_path):
    d = filled_label()
    d["image"] = "data/images/form_002.png"
    assert has_error(errors_of(tmp_path, d), "image")
    d2 = filled_label("form_999")
    assert has_error(errors_of(tmp_path, d2), "image", "없다")


def test_invalid_json_and_missing_path(tmp_path, capsys):
    bad = tmp_path / "form_001.json"
    bad.write_text("{", encoding="utf-8")
    assert vl.validate_file(bad)
    assert vl.main([str(bad), str(tmp_path / "nope.json")]) == 1
    assert "검사 2개 / 통과 0개 / 오류 2개" in capsys.readouterr().out


# ---------- 메모 코드 (schema.md 5.1) / ambiguous 후보 ----------

ROOT = Path(__file__).resolve().parents[1]


def md_memo_codes():
    text = (ROOT / "docs" / "schema.md").read_text(encoding="utf-8")
    section = text.split("### 5.1 메모 코드 목록", 1)[1]
    codes = []
    for line in section.splitlines():
        if line.startswith("- "):  # 표가 끝난 뒤의 설명 문단
            break
        m = re.match(r"^\| `([A-Z_]+)` \|", line)
        if m:
            codes.append(m.group(1))
    return codes


def test_memo_codes_in_schema_md_match_schema_json():
    codes = md_memo_codes()
    schema = json.loads((ROOT / "docs" / "schema.json").read_text(encoding="utf-8"))
    enum = schema["$defs"]["memo_code"]["enum"]
    assert len(codes) == 16 and len(set(codes)) == len(codes)
    assert set(codes) == set(enum) and len(enum) == len(set(enum))


def test_all_listed_memo_codes_pass(tmp_path):
    d = filled_label()
    d["fields"]["name"]["memo"] = md_memo_codes()
    d["doc_memo"] = ["SCAN_ARTIFACT"]
    assert errors_of(tmp_path, d) == []


def test_unknown_field_memo_code_fails(tmp_path):
    d = filled_label()
    d["fields"]["name"]["memo"] = ["MISSING_REQURED"]
    assert has_error(errors_of(tmp_path, d), "fields.name.memo")


def test_unknown_doc_memo_code_fails(tmp_path):
    d = filled_label()
    d["doc_memo"] = ["scan_artifact"]
    assert has_error(errors_of(tmp_path, d), "doc_memo")


def test_ambiguous_with_empty_candidates_passes(tmp_path):
    d = filled_label()
    d["fields"]["name"]["status"] = "ambiguous"
    assert d["fields"]["name"]["candidates"] == []
    assert errors_of(tmp_path, d) == []
