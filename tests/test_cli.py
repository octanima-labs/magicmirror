from pathlib import Path

import pytest
from PIL import Image, features

import magicmirror
from magicmirror.cli import main
from magicmirror.conversion import convert


def save_image(path: Path, image_format: str | None = None) -> None:
    Image.new("RGB", (2, 2), color=(255, 0, 0)).save(path, image_format)


def assert_image_format(path: Path, image_format: str) -> None:
    with Image.open(path) as image:
        assert image.format == image_format


def assert_image_size(path: Path, size: tuple[int, int]) -> None:
    with Image.open(path) as image:
        assert image.size == size


def skip_without_webp() -> None:
    if not features.check("webp"):
        pytest.skip("Pillow was built without WEBP support")


def test_package_exposes_convert() -> None:
    assert magicmirror.convert is convert


def test_cli_converts_single_file_and_prints_output_path(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    skip_without_webp()
    source = tmp_path / "source.webp"
    dest = tmp_path / "dest.png"
    save_image(source, "WEBP")

    assert main([str(source), str(dest)]) == 0

    captured = capsys.readouterr()
    assert captured.out == f"{dest}\n"
    assert captured.err == ""
    assert_image_format(dest, "PNG")


def test_cli_converts_directory_and_prints_output_paths(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source_dir = tmp_path / "source"
    dest_dir = tmp_path / "dest"
    source_dir.mkdir()
    save_image(source_dir / "a.png", "PNG")
    save_image(source_dir / "b.png", "PNG")
    save_image(source_dir / "ignored.jpg", "JPEG")

    assert main([str(source_dir), str(dest_dir), "--src-ext", "png", "--dst-ext", "jpg"]) == 0

    captured = capsys.readouterr()
    assert captured.out == f"{dest_dir / 'a.jpg'}\n{dest_dir / 'b.jpg'}\n"
    assert captured.err == ""
    assert sorted(path.name for path in dest_dir.iterdir()) == ["a.jpg", "b.jpg"]


def test_cli_accepts_options_before_paths(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.jpg"
    save_image(source, "PNG")

    assert main(["--src-ext", "png", "--dst-ext", "jpg", str(source), str(dest)]) == 0

    captured = capsys.readouterr()
    assert captured.out == f"{dest}\n"
    assert captured.err == ""
    assert_image_format(dest, "JPEG")


def test_cli_reports_conversion_errors_with_argparse_style(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source_dir = tmp_path / "source"
    dest_dir = tmp_path / "dest"
    source_dir.mkdir()

    with pytest.raises(SystemExit) as exc_info:
        main([str(source_dir), str(dest_dir), "--dst-ext", "png"])

    captured = capsys.readouterr()
    assert exc_info.value.code == 2
    assert "usage: magicmirror" in captured.err
    assert "error: Directory conversion requires src_ext" in captured.err


def test_cli_forwards_image_options(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.jpg"
    Image.new("RGB", (8, 4), color=(255, 0, 0)).save(source, "PNG")

    assert main([str(source), str(dest), "--width", "4", "--quality", "80"]) == 0

    captured = capsys.readouterr()
    assert captured.out == f"{dest}\n"
    assert captured.err == ""
    assert_image_size(dest, (4, 2))
