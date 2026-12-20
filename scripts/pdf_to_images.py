"""스캔 PDF의 각 페이지에 들어 있는 스캔 이미지를 원본 바이트 그대로 꺼낸다.

사용법:
    uv run python scripts/pdf_to_images.py preview [--thumbs DIR]
    uv run python scripts/pdf_to_images.py convert --map map.csv [--overwrite]

- 재렌더링(래스터화)하지 않는다. 페이지마다 내장 이미지가 정확히 1개여야 하고 페이지 회전은 0이어야 한다.
- 내장 이미지 바이트(extract_image의 image)를 재인코딩·변환 없이 그대로 저장한다.
  확장자는 내장 형식을 따른다(png -> .png, jpeg/jpg -> .jpg). 그 외 형식은 검증 오류로 보고 아무것도 쓰지 않는다.
- preview는 data/images/에 아무것도 쓰지 않는다(--thumbs로 준 DIR에만 72dpi 썸네일 저장).
- convert는 검증 오류가 하나라도 있으면 파일을 하나도 쓰지 않고 종료 코드 1로 끝난다.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
import unicodedata
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PDF = ROOT / "data" / "raw" / "scan_all.pdf"
DEFAULT_OUT = ROOT / "data" / "images"

JPEG_QUALITY = 95  # preview 썸네일 전용
# 내장 이미지 ext -> 저장 확장자. 여기 없는 형식은 검증 오류.
EXT_MAP = {"png": ".png", "jpeg": ".jpg", "jpg": ".jpg"}
THUMB_DPI = 72
TEXT_PREVIEW_LEN = 40
NO_TEXT_LABEL = "(텍스트 없음: 스캔 이미지)"

# 영문·숫자·_·-·한글 음절(가-힣)만 허용. 공백, '/', '.' 은 거부. (NFC 정규화 후 검사)
SCENARIO_RE = re.compile(r"^[A-Za-z0-9_\-가-힣]+$")


def page_issues(page: pymupdf.Page) -> list[str]:
    """convert가 처리할 수 없는 페이지 상태(이미지 개수 != 1, 회전 != 0)를 문장으로 돌려준다."""
    issues: list[str] = []
    n_images = len(page.get_images(full=True))
    if n_images != 1:
        issues.append(f"내장 이미지가 {n_images}개 (정확히 1개여야 함)")
    if page.rotation != 0:
        issues.append(f"페이지 회전이 {page.rotation}도 (0이어야 함)")
    return issues


def embedded_info(doc: pymupdf.Document, page: pymupdf.Page) -> tuple[str, str]:
    """(원본 이미지 px 문자열, 내장 형식 ext). 이미지가 1개가 아니면 개수를 표시한다."""
    images = page.get_images(full=True)
    if len(images) != 1:
        return f"(이미지 {len(images)}개)", "-"
    xref = images[0][0]
    info = doc.extract_image(xref)
    return f"{info['width']}x{info['height']}", str(info["ext"])


def cmd_preview(pdf: Path, thumbs: Path | None) -> int:
    if not pdf.is_file():
        print(f"PDF를 찾을 수 없음: {pdf}", file=sys.stderr)
        return 1
    if thumbs is not None:
        thumbs.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(pdf) as doc:
        total = doc.page_count
        print(
            f"{'page':>4}  {'크기(pt)':>13}  {'방향':<4}  {'원본 이미지(px)':>15}  "
            f"{'내장 형식(ext)':<12}  {'비고':<10}  텍스트 앞 {TEXT_PREVIEW_LEN}자"
        )
        for i in range(total):
            page = doc[i]
            w, h = page.rect.width, page.rect.height  # 회전이 반영된 크기
            orient = "가로" if w > h else "세로" if h > w else "정사각"
            text = " ".join(page.get_text().split())[:TEXT_PREVIEW_LEN] or NO_TEXT_LABEL
            size_px, ext = embedded_info(doc, page)
            note = f"회전{page.rotation}" if page.rotation != 0 else ""
            print(
                f"{i + 1:>4}  {f'{w:.1f}x{h:.1f}':>13}  {orient:<4}  "
                f"{size_px:>15}  {ext:<12}  {note:<10}  {text}"
            )
            if thumbs is not None:
                page.get_pixmap(dpi=THUMB_DPI).save(thumbs / f"p{i + 1:03d}.jpg", jpg_quality=JPEG_QUALITY)
        print(f"총 {total}쪽")
        exts: dict[str, int] = {}
        for i in range(total):
            ext = embedded_info(doc, doc[i])[1]
            exts[ext] = exts.get(ext, 0) + 1
        print("내장 형식 요약: " + ", ".join(f"{k} {v}쪽" for k, v in sorted(exts.items())))
    if thumbs is not None:
        print(f"썸네일 저장: {thumbs}")
    return 0


def read_map(csv_path: Path) -> tuple[list[tuple[int, str]], list[str]]:
    """CSV를 (page, scenario) 목록으로 읽는다. scenario는 NFC로 정규화한다. 형식 오류는 errors로 모은다."""
    rows: list[tuple[int, str]] = []
    errors: list[str] = []
    with csv_path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or {"page", "scenario"} - set(
            n.strip() for n in reader.fieldnames
        ):
            return [], [f"CSV 헤더는 page,scenario 여야 함 (읽은 헤더: {reader.fieldnames})"]
        for lineno, raw in enumerate(reader, start=2):
            row = {(k or "").strip(): (v or "").strip() for k, v in raw.items()}
            page_s = row.get("page", "")
            scenario = unicodedata.normalize("NFC", row.get("scenario", ""))
            if not page_s and not scenario:
                continue  # 빈 줄
            try:
                page = int(page_s)
            except ValueError:
                errors.append(f"{lineno}행: page가 정수가 아님: {page_s!r}")
                continue
            rows.append((page, scenario))
    return rows, errors


def validate(rows: list[tuple[int, str]], total: int) -> list[str]:
    errors: list[str] = []
    seen_pages: dict[int, int] = {}
    seen_names: dict[str, list[str]] = {}  # casefold 키 -> 원래 이름들
    for page, name in rows:
        name = unicodedata.normalize("NFC", name)
        seen_pages[page] = seen_pages.get(page, 0) + 1
        seen_names.setdefault(name.casefold(), []).append(name)
        if not 1 <= page <= total:
            errors.append(f"페이지 범위 밖: {page} (유효 범위 1~{total})")
        if not name:
            errors.append(f"page {page}: scenario가 비어 있음")
        elif not SCENARIO_RE.match(name):
            errors.append(f"page {page}: scenario에 허용되지 않는 문자: {name!r} (한글·영숫자·_·-만 허용)")
    errors += [f"중복 페이지: {p} ({n}번 등장)" for p, n in seen_pages.items() if n > 1]
    errors += [
        f"중복 scenario 이름(대소문자 무시): {names!r} ({len(names)}번 등장)"
        for key, names in seen_names.items()
        if key and len(names) > 1
    ]
    missing = [p for p in range(1, total + 1) if p not in seen_pages]
    if missing:
        errors.append(f"대응표에 없는 페이지 {len(missing)}개: {missing}")
    return errors


def extract_original(doc: pymupdf.Document, page: pymupdf.Page) -> tuple[bytes, str]:
    """페이지의 내장 이미지 1개를 (원본 바이트, 저장 확장자)로 돌려준다. 지원하지 않는 ext면 ValueError."""
    xref = page.get_images(full=True)[0][0]
    info = doc.extract_image(xref)
    ext = str(info["ext"]).lower()
    if ext not in EXT_MAP:
        raise ValueError(f"지원하지 않는 내장 형식: {ext!r} (png, jpeg만 허용)")
    return info["image"], EXT_MAP[ext]


def cmd_convert(pdf: Path, out: Path, map_csv: Path, overwrite: bool) -> int:
    if not pdf.is_file():
        print(f"PDF를 찾을 수 없음: {pdf}", file=sys.stderr)
        return 1
    if not map_csv.is_file():
        print(f"대응표를 찾을 수 없음: {map_csv}", file=sys.stderr)
        return 1
    rows, errors = read_map(map_csv)
    encoded: list[tuple[str, str, bytes]] = []  # (파일명, 확장자, 원본 바이트)
    with pymupdf.open(pdf) as doc:
        if not errors:
            errors = validate(rows, doc.page_count)
            for i in range(doc.page_count):
                errors += [f"page {i + 1}: {m}" for m in page_issues(doc[i])]
        if not errors:
            # 전부 메모리에서 꺼낸 뒤 한꺼번에 쓴다. 추출 실패도 검증 오류로 취급한다.
            for page, name in rows:
                try:
                    data, ext = extract_original(doc, doc[page - 1])
                except Exception as e:  # noqa: BLE001 - 어떤 추출 오류든 파일 쓰기 전에 보고
                    errors.append(f"page {page}: 이미지 추출 실패: {e}")
                    continue
                encoded.append((name, ext, data))
            if not overwrite:  # 실제로 쓸 확장자 기준으로 기존 파일 검사
                errors += [
                    f"이미 존재하는 파일(--overwrite 필요): {out / (name + ext)}"
                    for name, ext, _ in encoded
                    if (out / (name + ext)).exists()
                ]
        if errors:
            print(f"검증 실패 {len(errors)}건. 아무 파일도 쓰지 않았음:", file=sys.stderr)
            for e in errors:
                print(f"  - {e}", file=sys.stderr)
            return 1
    out.mkdir(parents=True, exist_ok=True)
    for name, ext, data in encoded:
        (out / (name + ext)).write_bytes(data)
        print(f"저장: {out / (name + ext)}")
    print(f"완료: {len(encoded)}개")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pdf", type=Path, default=DEFAULT_PDF, help=f"기본값: {DEFAULT_PDF}")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help=f"기본값: {DEFAULT_OUT}")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("preview", help="페이지 목록 표 출력(변환 안 함)")
    p.add_argument("--thumbs", type=Path, help="72dpi 썸네일을 저장할 폴더")
    c = sub.add_parser("convert", help="대응표대로 내장 이미지를 원본 바이트 그대로 저장")
    c.add_argument("--map", type=Path, required=True, dest="map_csv", help="CSV (열: page,scenario)")
    c.add_argument("--overwrite", action="store_true", help="이미 있는 파일을 덮어씀")
    args = parser.parse_args(argv)
    if args.command == "preview":
        return cmd_preview(args.pdf, args.thumbs)
    return cmd_convert(args.pdf, args.out, args.map_csv, args.overwrite)


if __name__ == "__main__":
    sys.exit(main())
