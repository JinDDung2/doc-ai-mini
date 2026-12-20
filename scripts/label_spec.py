"""라벨 파일의 필드 목록과 빈칸 구조 (docs/schema.md 1절·3.1).

validate_labels.py와 new_label.py가 함께 쓴다. 필드 구분(required/optional/conditional)이나
빈칸 구조가 바뀌면 이 파일과 docs/schema.md, docs/schema.json을 같이 고친다.
"""

from __future__ import annotations

import copy

# (field, 구분, 조건부 그룹, 값 형식). 순서는 schema.md 1절 표 순서다. bank_area(forbidden)는 넣지 않는다.
FIELDS: list[tuple[str, str, str | None, str]] = [
    ("write_date", "required", None, "rn"),
    ("name", "required", None, "text"),
    ("name_en", "optional", None, "rn"),
    ("seal_top", "required", None, "seal"),
    ("birth_date", "required", None, "rn"),
    ("addr_home", "conditional", "addr", "rn"),
    ("addr_work", "conditional", "addr", "rn"),
    ("tel_home", "conditional", "tel", "rn"),
    ("tel_work", "conditional", "tel", "rn"),
    ("mobile", "conditional", "tel", "rn"),
    ("email", "optional", None, "text"),
    ("job", "required", None, "job"),
    ("sms_consent", "required", None, "sms"),
    ("mail_to", "optional", None, "mail_to"),
    ("applicant_name", "required", None, "text"),
    ("seal_bottom", "required", None, "seal"),
]

FIELD_NAMES = [f[0] for f in FIELDS]
KIND = {name: kind for name, kind, _, _ in FIELDS}
GROUP = {name: group for name, _, group, _ in FIELDS}
FORMAT = {name: fmt for name, _, _, fmt in FIELDS}

EMPTY_STATUSES = ("empty_optional", "missing_required")
FILLED_STATUSES = ("filled", "ambiguous")

# schema.md 3.1 빈칸 구조 (status, memo, candidates 제외)
_EMPTY_BODY = {
    "rn": {"raw": None, "normalized": None},
    "text": {"value": None},
    "seal": {"value": {"present": False, "kind": None, "position": None}},
    "sms": {"value": None, "marks": []},
    "mail_to": {"value": "none", "marks": []},
    "job": {"value": [], "detail": None, "marks": []},
}


def empty_body(fmt: str) -> dict:
    return copy.deepcopy(_EMPTY_BODY[fmt])


def empty_status(name: str) -> str:
    """빈칸일 때 이 필드의 기본 status: required/conditional은 missing_required, optional은 empty_optional."""
    return "empty_optional" if KIND[name] == "optional" else "missing_required"


def empty_field(name: str) -> dict:
    return {"status": empty_status(name), **empty_body(FORMAT[name]), "memo": [], "candidates": []}
