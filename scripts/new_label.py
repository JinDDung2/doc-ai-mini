"""빈 라벨 틀 하나를 만든다 (docs/schema.md 5절 구조, 모든 칸은 3.1 빈칸 구조).

사용: uv run python scripts/new_label.py form_001 [--out data/labels] [--labeler human_01]

이미 있는 파일은 덮어쓰지 않고 실패한다 (종료 코드 1).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import label_spec as spec  # noqa: E402

KST = timezone(timedelta(hours=9))
SCHEMA_VERSION = "v0.1"
GUIDE_VERSION = "v1.0"


def build_template(doc_id: str, labeler: str = "human_01", now: datetime | None = None) -> dict:
    now = now or datetime.now(KST)
    return {
        "doc_id": doc_id,
        "image": f"data/images/{doc_id}.png",
        "schema_version": SCHEMA_VERSION,
        "guide_version": GUIDE_VERSION,
        "labeler": labeler,
        "labeled_at": now.astimezone(KST).replace(microsecond=0).isoformat(),
        "fields": {name: spec.empty_field(name) for name in spec.FIELD_NAMES},
        "doc_memo": [],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="빈 라벨 틀 만들기")
    ap.add_argument("doc_id")
    ap.add_argument("--out", default="data/labels")
    ap.add_argument("--labeler", default="human_01")
    args = ap.parse_args(argv)

    if not re.fullmatch(r"form_\d{3}", args.doc_id):
        print(f"doc_id 형식 오류: {args.doc_id!r} (예: form_001)", file=sys.stderr)
        return 1
    if not re.fullmatch(r"human_\d{2}|ai_.+", args.labeler):
        print(f"labeler 형식 오류: {args.labeler!r} (human_NN 또는 ai_<모델>)", file=sys.stderr)
        return 1

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{args.doc_id}.json"
    text = json.dumps(build_template(args.doc_id, args.labeler), ensure_ascii=False, indent=2) + "\n"
    try:
        with open(target, "x", encoding="utf-8") as fp:  # "x": 이미 있으면 FileExistsError
            fp.write(text)
    except FileExistsError:
        print(f"이미 있다. 덮어쓰지 않는다: {target}", file=sys.stderr)
        return 1
    print(f"만들었다: {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
