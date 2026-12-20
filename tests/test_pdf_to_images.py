import importlib.util
import unicodedata
from pathlib import Path

import pymupdf
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "pdf_to_images.py"
spec = importlib.util.spec_from_file_location("pdf_to_images", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def make_pixmap(w, h, color, *, cs=None, alpha=False) -> pymupdf.Pixmap:
    pix = pymupdf.Pixmap(cs or pymupdf.csRGB, pymupdf.IRect(0, 0, w, h), alpha)
    pix.set_rect(pix.irect, color)
    return pix


def jpeg_bytes(w, h, color) -> bytes:
    return make_pixmap(w, h, color).tobytes("jpg")


def png_bytes(w, h, color, **kw) -> bytes:
    return make_pixmap(w, h, color, **kw).tobytes("png")


# 페이지에 넣는 이미지(서로 다른 색 -> PyMuPDF가 같은 이미지로 합치지 않음)
JPEG_A = jpeg_bytes(60, 90, (200, 30, 30))
JPEG_C = jpeg_bytes(60, 90, (30, 200, 30))
PNG_B = png_bytes(90, 60, (30, 30, 200))


@pytest.fixture
def pdf(tmp_path) -> Path:
    """3쪽: 1=JPEG 60x90(텍스트), 2=PNG 90x60(텍스트), 3=JPEG 60x90(텍스트 없음). 각 쪽 이미지 1개."""
    path = tmp_path / "t.pdf"
    doc = pymupdf.open()
    p = doc.new_page(width=144, height=216)
    p.insert_image(p.rect, stream=JPEG_A)
    p.insert_text((10, 50), "Page one text")
    p = doc.new_page(width=216, height=144)
    p.insert_image(p.rect, stream=PNG_B)
    p.insert_text((10, 50), "Page two text")
    p = doc.new_page(width=144, height=216)
    p.insert_image(p.rect, stream=JPEG_C)
    doc.save(path)
    doc.close()
    return path


def write_map(tmp_path, body: str) -> Path:
    p = tmp_path / "map.csv"
    p.write_text("page,scenario\n" + body, encoding="utf-8")
    return p


def run_convert(pdf, out, map_csv, *extra) -> int:
    return mod.main(["--pdf", str(pdf), "--out", str(out), "convert", "--map", str(map_csv), *extra])


def extracted(pdf_path, page_no) -> tuple[bytes, str]:
    """PDF 페이지의 내장 이미지를 extract_image로 직접 꺼낸 (바이트, ext) — 기대값 계산용."""
    with pymupdf.open(pdf_path) as doc:
        xref = doc[page_no - 1].get_images(full=True)[0][0]
        info = doc.extract_image(xref)
        return info["image"], info["ext"]


def test_convert_ok_keeps_original_size_and_ext(tmp_path, pdf):
    out = tmp_path / "out"
    m = write_map(tmp_path, "1,한글_a-1\n2,b\n3,c\n")
    assert run_convert(pdf, out, m) == 0
    # JPEG 내장 -> .jpg, PNG 내장 -> .png
    assert sorted(f.name for f in out.iterdir()) == ["b.png", "c.jpg", "한글_a-1.jpg"]
    # 페이지 크기(pt)가 아니라 내장 이미지 원본 픽셀 크기
    pix = pymupdf.Pixmap(str(out / "한글_a-1.jpg"))
    assert (pix.width, pix.height) == (60, 90)
    pix = pymupdf.Pixmap(str(out / "b.png"))
    assert (pix.width, pix.height) == (90, 60)


def test_jpeg_bytes_are_copied_unchanged(tmp_path, pdf):
    out = tmp_path / "out"
    assert run_convert(pdf, out, write_map(tmp_path, "1,a\n2,b\n3,c\n")) == 0
    for page_no, name in ((1, "a"), (3, "c")):
        data, ext = extracted(pdf, page_no)
        assert ext == "jpeg"
        assert (out / f"{name}.jpg").read_bytes() == data
    assert (out / "a.jpg").read_bytes() == JPEG_A
    assert (out / "c.jpg").read_bytes() == JPEG_C


def test_png_bytes_are_copied_unchanged_as_png(tmp_path, pdf):
    out = tmp_path / "out"
    assert run_convert(pdf, out, write_map(tmp_path, "1,a\n2,b\n3,c\n")) == 0
    data, ext = extracted(pdf, 2)
    assert ext == "png"
    saved = (out / "b.png").read_bytes()
    assert saved == data  # 재인코딩 없이 extract_image 결과와 바이트 동일
    assert saved[:8] == b"\x89PNG\r\n\x1a\n"
    assert not (out / "b.jpg").exists()


def test_unsupported_embedded_format_fails_and_writes_nothing(tmp_path, pdf, capsys, monkeypatch):
    out = tmp_path / "out"
    monkeypatch.setattr(mod, "EXT_MAP", {"jpeg": ".jpg", "jpg": ".jpg"})  # png를 '지원 안 함'으로 만든다
    assert run_convert(pdf, out, write_map(tmp_path, "1,a\n2,b\n3,c\n")) == 1
    err = capsys.readouterr().err
    assert "page 2:" in err and "지원하지 않는 내장 형식" in err and "'png'" in err
    assert "page 1:" not in err
    assert not out.exists()  # 정상 페이지(1, 3)도 쓰지 않음


def test_page_without_or_with_two_images_fails(tmp_path, capsys):
    path = tmp_path / "bad.pdf"
    doc = pymupdf.open()
    p = doc.new_page(width=100, height=100)
    p.insert_image(p.rect, stream=JPEG_A)  # 1쪽: 정상
    doc.new_page(width=100, height=100)  # 2쪽: 이미지 0개
    p = doc.new_page(width=100, height=100)  # 3쪽: 이미지 2개
    p.insert_image(pymupdf.Rect(0, 0, 50, 50), stream=JPEG_C)
    p.insert_image(pymupdf.Rect(50, 50, 100, 100), stream=PNG_B)
    doc.save(path)
    doc.close()
    out = tmp_path / "out"
    assert run_convert(path, out, write_map(tmp_path, "1,a\n2,b\n3,c\n")) == 1
    err = capsys.readouterr().err
    assert "page 2: 내장 이미지가 0개" in err
    assert "page 3: 내장 이미지가 2개" in err
    assert "page 1:" not in err
    assert not out.exists()


def test_rotated_page_fails(tmp_path, capsys):
    path = tmp_path / "rot.pdf"
    doc = pymupdf.open()
    p = doc.new_page(width=100, height=100)
    p.insert_image(p.rect, stream=JPEG_A)
    p.set_rotation(90)
    doc.save(path)
    doc.close()
    out = tmp_path / "out"
    assert run_convert(path, out, write_map(tmp_path, "1,a\n")) == 1
    assert "회전이 90도" in capsys.readouterr().err
    assert not out.exists()


def test_scenario_nfd_is_normalized_to_nfc(tmp_path, pdf):
    nfd = unicodedata.normalize("NFD", "한글_가나")
    nfc = unicodedata.normalize("NFC", "한글_가나")
    assert nfd != nfc
    out = tmp_path / "out"
    assert run_convert(pdf, out, write_map(tmp_path, f"1,{nfd}\n2,b\n3,c\n")) == 0
    names = [f.name for f in out.iterdir()]
    assert f"{nfc}.jpg" in names
    assert f"{nfd}.jpg" not in names  # 저장 이름은 NFC


def test_nfd_and_nfc_same_name_is_duplicate(tmp_path, pdf, capsys):
    nfd = unicodedata.normalize("NFD", "가나")
    nfc = unicodedata.normalize("NFC", "가나")
    out = tmp_path / "out"
    assert run_convert(pdf, out, write_map(tmp_path, f"1,{nfd}\n2,{nfc}\n3,c\n")) == 1
    assert "중복 scenario" in capsys.readouterr().err
    assert not out.exists()


def test_scenario_duplicates_are_casefold(tmp_path, pdf, capsys):
    out = tmp_path / "out"
    assert run_convert(pdf, out, write_map(tmp_path, "1,A1\n2,a1\n3,c\n")) == 1
    err = capsys.readouterr().err
    assert "중복 scenario" in err and "A1" in err and "a1" in err
    assert not out.exists()


def test_convert_utf8_bom_map(tmp_path, pdf):
    out = tmp_path / "out"
    m = tmp_path / "map.csv"
    m.write_text("page,scenario\n1,a\n2,b\n3,c\n", encoding="utf-8-sig")
    assert run_convert(pdf, out, m) == 0
    assert len(list(out.iterdir())) == 3


@pytest.mark.parametrize(
    "body, expected",
    [
        ("1,a\n2,b\n", "대응표에 없는 페이지"),
        ("1,a\n1,b\n2,c\n3,d\n", "중복 페이지"),
        ("1,a\n2,a\n3,c\n", "중복 scenario"),
        ("1,a\n2,b\n3,c\n4,d\n", "범위 밖"),
        ("0,a\n1,b\n2,c\n3,d\n", "범위 밖"),
        ("1,a b\n2,b\n3,c\n", "허용되지 않는 문자"),
        ("1,a/b\n2,b\n3,c\n", "허용되지 않는 문자"),
        ("1,a.jpg\n2,b\n3,c\n", "허용되지 않는 문자"),
        ("x,a\n2,b\n3,c\n", "정수가 아님"),
        ("1,\n2,b\n3,c\n", "비어 있음"),
    ],
)
def test_convert_validation_fails_and_writes_nothing(tmp_path, pdf, capsys, body, expected):
    out = tmp_path / "out"
    assert run_convert(pdf, out, write_map(tmp_path, body)) == 1
    assert expected in capsys.readouterr().err
    assert not out.exists()  # 폴더조차 만들지 않음


def test_convert_reports_all_errors(tmp_path, pdf, capsys):
    out = tmp_path / "out"
    assert run_convert(pdf, out, write_map(tmp_path, "1,a\n1,b\n9,a\n")) == 1
    err = capsys.readouterr().err
    assert "중복 페이지" in err and "중복 scenario" in err and "범위 밖" in err and "대응표에 없는" in err
    assert not out.exists()


def test_existing_file_requires_overwrite(tmp_path, pdf, capsys):
    out = tmp_path / "out"
    out.mkdir()
    (out / "a.jpg").write_bytes(b"old")
    m = write_map(tmp_path, "1,a\n2,b\n3,c\n")
    assert run_convert(pdf, out, m) == 1
    assert "--overwrite" in capsys.readouterr().err
    assert [f.name for f in out.iterdir()] == ["a.jpg"]  # 새 파일 안 씀
    assert (out / "a.jpg").read_bytes() == b"old"
    assert run_convert(pdf, out, m, "--overwrite") == 0
    assert (out / "a.jpg").read_bytes() == JPEG_A
    assert sorted(f.name for f in out.iterdir()) == ["a.jpg", "b.png", "c.jpg"]


def test_existing_file_check_uses_actual_ext(tmp_path, pdf, capsys):
    """page 2는 PNG라 b.png가 실제 대상. b.jpg가 있어도 충돌이 아니고, b.png가 있으면 충돌."""
    out = tmp_path / "out"
    out.mkdir()
    (out / "b.jpg").write_bytes(b"unrelated")
    m = write_map(tmp_path, "1,a\n2,b\n3,c\n")
    assert run_convert(pdf, out, m) == 0
    assert (out / "b.jpg").read_bytes() == b"unrelated"  # 건드리지 않음
    assert run_convert(pdf, out, m) == 1  # 이제 a.jpg/b.png/c.jpg 모두 존재
    assert "b.png" in capsys.readouterr().err


def test_preview_writes_only_thumbs(tmp_path, pdf, capsys):
    out, thumbs = tmp_path / "out", tmp_path / "thumbs"
    assert mod.main(["--pdf", str(pdf), "--out", str(out), "preview", "--thumbs", str(thumbs)]) == 0
    text = capsys.readouterr().out
    assert "60x90" in text and "90x60" in text  # 원본 이미지 px
    assert "jpeg" in text and "png" in text  # 내장 형식
    assert "jpeg 2쪽" in text and "png 1쪽" in text
    assert "가로" in text and "세로" in text
    assert "Page one text" in text and mod.NO_TEXT_LABEL in text
    assert not out.exists()
    assert sorted(f.name for f in thumbs.iterdir()) == ["p001.jpg", "p002.jpg", "p003.jpg"]
    assert (pymupdf.Pixmap(str(thumbs / "p001.jpg")).width) == 144


def test_preview_flags_image_count_not_one(tmp_path, capsys):
    path = tmp_path / "z.pdf"
    doc = pymupdf.open()
    doc.new_page(width=100, height=100)
    doc.save(path)
    doc.close()
    assert mod.main(["--pdf", str(path), "preview"]) == 0
    assert "(이미지 0개)" in capsys.readouterr().out
