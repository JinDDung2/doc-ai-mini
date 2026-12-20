"""라벨 JSON 검사기.

사용: uv run python scripts/validate_labels.py <폴더 또는 파일...>

1단계: docs/schema.json(JSON Schema)으로 형태 검사.
2단계: JSON Schema로 표현하기 어려운 규칙(docs/schema.md 3절·3.1·2.1)을 코드로 검사.
오류는 모아서 출력하고, 하나라도 있으면 종료 코드 1.
"""

from __future__ import annotations

import json
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from jsonschema import Draft202012Validator, FormatChecker  # noqa: E402

import label_spec as spec  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = REPO_ROOT / "docs" / "schema.json"

_validator: Draft202012Validator | None = None


def get_validator() -> Draft202012Validator:
    global _validator
    if _validator is None:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        _validator = Draft202012Validator(schema, format_checker=FormatChecker())
    return _validator


def _loc(path) -> str:
    return ".".join(str(p) for p in path) or "(최상위)"


def schema_errors(data) -> list[str]:
    errs = sorted(get_validator().iter_errors(data), key=lambda e: [str(p) for p in e.absolute_path])
    return [f"{_loc(e.absolute_path)}: {e.message}" for e in errs]


# ---------- 값이 비어 있는지 / 빈칸 구조인지 ----------

def _is_blank_str(v) -> bool:
    return v is None or (isinstance(v, str) and v.strip() == "")


def has_content(fmt: str, f: dict) -> bool:
    """filled/ambiguous 칸이 값을 가졌는지."""
    if fmt == "rn":
        return not _is_blank_str(f["raw"]) and f["normalized"] is not None
    if fmt == "text":
        return not _is_blank_str(f["value"])
    if fmt == "seal":
        return f["value"]["present"] is True
    if fmt == "sms":
        return f["value"] is not None
    if fmt == "mail_to":
        return f["value"] != "none"
    if fmt == "job":
        return len(f["value"]) > 0
    raise ValueError(fmt)


def is_empty_structure(fmt: str, f: dict) -> bool:
    """3.1 빈칸 구조와 값 부분이 같은지. marks는 종이 표시 기록이라 비교하지 않는다."""
    body = spec.empty_body(fmt)
    return all(f[k] == v for k, v in body.items() if k != "marks")


def _check_date(path: str, s: str | None, errs: list[str]) -> None:
    if s is None:
        return
    try:
        date.fromisoformat(s)
    except ValueError:
        errs.append(f"{path}: 실제로 없는 날짜다: {s!r}")


def semantic_errors(data: dict, path: Path, root: Path) -> list[str]:
    errs: list[str] = []
    doc_id = data["doc_id"]

    if path.name != f"{doc_id}.json":
        errs.append(f"파일 이름 {path.name!r}이 doc_id와 다르다 (기대: {doc_id}.json)")
    expected_image = f"data/images/{doc_id}.png"
    if data["image"] != expected_image:
        errs.append(f"image: {data['image']!r}이 {expected_image!r}와 다르다")
    elif not (root / expected_image).is_file():
        errs.append(f"image: 파일이 없다 ({expected_image})")

    try:
        ts = datetime.fromisoformat(data["labeled_at"])
        if ts.tzinfo is None:
            errs.append("labeled_at: 시간대가 없다")
    except ValueError:
        errs.append(f"labeled_at: 읽을 수 없는 시각이다: {data['labeled_at']!r}")

    fields = data["fields"]
    for name in spec.FIELD_NAMES:
        f = fields[name]
        fmt = spec.FORMAT[name]
        status = f["status"]
        p = f"fields.{name}"

        if fmt == "rn" and name in ("write_date", "birth_date"):
            _check_date(f"{p}.normalized", f["normalized"], errs)

        if status in spec.EMPTY_STATUSES:
            if not is_empty_structure(fmt, f):
                errs.append(f"{p}: status가 {status}인데 빈칸 구조(schema.md 3.1)가 아니다")
        else:
            if not has_content(fmt, f):
                errs.append(f"{p}: status가 {status}인데 값이 비어 있다")
            if fmt == "seal":
                v = f["value"]
                if v["present"] and (v["kind"] is None or v["position"] is None):
                    errs.append(f"{p}: present가 true이면 kind·position은 null일 수 없다 (4.4)")
                if not v["present"] and (v["kind"] is not None or v["position"] is not None):
                    errs.append(f"{p}: present가 false이면 kind·position은 null이다 (4.4)")

        # 구분(required/optional)과 status의 짝. conditional은 아래 그룹 규칙에서 본다.
        kind = spec.KIND[name]
        if kind == "required" and status == "empty_optional":
            errs.append(f"{p}: required 칸은 empty_optional이 될 수 없다 (비었으면 missing_required)")
        if kind == "optional" and status == "missing_required":
            errs.append(f"{p}: optional 칸은 missing_required가 될 수 없다 (비었으면 empty_optional)")

        if status != "ambiguous" and f["candidates"]:
            errs.append(f"{p}: status가 {status}인데 candidates가 비어 있지 않다 (ambiguous만 가능)")

        if fmt == "job" and "other" not in f["value"] and f["detail"] is not None:
            errs.append(f"{p}: value에 other가 없는데 detail이 null이 아니다 (2.1)")

    # 조건부 그룹
    groups: dict[str, list[str]] = {}
    for name in spec.FIELD_NAMES:
        if spec.GROUP[name]:
            groups.setdefault(spec.GROUP[name], []).append(name)
    for g, names in groups.items():
        any_filled = any(fields[n]["status"] in spec.FILLED_STATUSES for n in names)
        for n in names:
            st = fields[n]["status"]
            if st in spec.FILLED_STATUSES:
                continue
            if any_filled and st != "empty_optional":
                errs.append(f"fields.{n}: 그룹 {g}에 채워진 칸이 있으므로 빈칸은 empty_optional이어야 한다 (현재 {st})")
            if not any_filled and st != "missing_required":
                errs.append(f"fields.{n}: 그룹 {g}가 전부 비었으므로 missing_required여야 한다 (현재 {st})")
    return errs


def validate_file(path: Path, root: Path = REPO_ROOT) -> list[str]:
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return ["파일이 없다"]
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        return [f"JSON을 읽을 수 없다: {e}"]
    errs = schema_errors(data)
    if errs:  # 형태가 틀리면 2단계 검사는 의미가 없다
        return errs
    return semantic_errors(data, path, root)


def collect_targets(args: list[str]) -> list[Path]:
    out: list[Path] = []
    for a in args:
        p = Path(a)
        out.extend(sorted(p.rglob("*.json")) if p.is_dir() else [p])
    return out


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("사용: validate_labels.py <폴더 또는 파일...>", file=sys.stderr)
        return 2
    targets = collect_targets(argv)
    failed = 0
    for t in targets:
        errs = validate_file(t)
        if errs:
            failed += 1
            for e in errs:
                print(f"{t}: {e}")
    n = len(targets)
    print(f"검사 {n}개 / 통과 {n - failed}개 / 오류 {failed}개")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
