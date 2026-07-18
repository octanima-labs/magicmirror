from pathlib import Path

import pytest
from PIL import Image, features

from magicmirror.images import convert


def save_image(path: Path, image_format: str | None = None) -> None:
    Image.new("RGB", (2, 2), color=(255, 0, 0)).save(path, image_format)


def assert_image_format(path: Path, image_format: str) -> None:
    with Image.open(path) as image:
        assert image.format == image_format


def skip_without_webp() -> None:
    if not features.check("webp"):
        pytest.skip("Pillow was built without WEBP support")


def test_convert_single_webp_to_png(tmp_path: Path) -> None:
    skip_without_webp()
    source = tmp_path / "source.webp"
    dest = tmp_path / "dest.png"
    save_image(source, "WEBP")

    assert convert(source, dest) == [dest]

    assert_image_format(dest, "PNG")


def test_convert_single_png_to_jpg(tmp_path: Path) -> None:
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.jpg"
    save_image(source, "PNG")

    assert convert(source, dest) == [dest]

    assert_image_format(dest, "JPEG")


def test_convert_directory_filters_source_extension(tmp_path: Path) -> None:
    skip_without_webp()
    source_dir = tmp_path / "source"
    dest_dir = tmp_path / "dest"
    source_dir.mkdir()
    save_image(source_dir / "first.webp", "WEBP")
    save_image(source_dir / "second.webp", "WEBP")
    save_image(source_dir / "ignored.png", "PNG")
    (source_dir / "ignored.txt").write_text("not an image")

    outputs = convert(source_dir, dest_dir, src_ext="webp", dst_ext="png")

    assert outputs == [dest_dir / "first.png", dest_dir / "second.png"]
    assert sorted(path.name for path in dest_dir.iterdir()) == ["first.png", "second.png"]
    assert_image_format(dest_dir / "first.png", "PNG")
    assert_image_format(dest_dir / "second.png", "PNG")


def test_missing_destination_extension_raises_clear_error(tmp_path: Path) -> None:
    source = tmp_path / "source.png"
    dest = tmp_path / "dest"
    save_image(source, "PNG")

    with pytest.raises(ValueError, match="Missing destination extension"):
        convert(source, dest)


def test_missing_source_extension_raises_clear_error(tmp_path: Path) -> None:
    source = tmp_path / "source"
    dest = tmp_path / "dest.png"
    save_image(source, "PNG")

    with pytest.raises(ValueError, match="Missing source extension"):
        convert(source, dest)


def test_missing_directory_extension_flags_raise_clear_errors(tmp_path: Path) -> None:
    source_dir = tmp_path / "source"
    dest_dir = tmp_path / "dest"
    source_dir.mkdir()

    with pytest.raises(ValueError, match="Directory conversion requires src_ext"):
        convert(source_dir, dest_dir, dst_ext="png")
    with pytest.raises(ValueError, match="Directory conversion requires dst_ext"):
        convert(source_dir, dest_dir, src_ext="webp")


def test_unsupported_extension_raises_clear_error(tmp_path: Path) -> None:
    source = tmp_path / "source.bmp"
    dest = tmp_path / "dest.png"
    save_image(source, "BMP")

    with pytest.raises(ValueError, match="Unsupported source extension"):
        convert(source, dest)


def test_nonexistent_source_raises_file_not_found(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        convert(tmp_path / "missing.png", tmp_path / "dest.png")
