import shutil
import tarfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from magicmirror import convert
from magicmirror import archives
from magicmirror.cli import main


FIXTURES = Path(__file__).parent / "fixtures"


def zip_names(path: Path) -> list[str]:
    with ZipFile(path) as archive:
        return sorted(archive.namelist())


def tar_names(path: Path) -> list[str]:
    with tarfile.open(path, "r:*") as archive:
        return sorted(archive.getnames())


def create_zip(path: Path) -> None:
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("empty/", "")
        archive.writestr("hello.txt", "hello\n")
        archive.writestr("nested/deep.txt", "deep\n")


def create_tar(path: Path, mode: str = "w") -> None:
    source = path.parent / f"fake-source-{path.stem}"
    if source.exists():
        shutil.rmtree(source)
    (source / "nested").mkdir(parents=True)
    (source / "empty").mkdir(exist_ok=True)
    (source / "hello.txt").write_text("hello\n", encoding="utf-8")
    (source / "nested" / "deep.txt").write_text("deep\n", encoding="utf-8")
    with tarfile.open(path, mode) as archive:
        archive.add(source / "empty", arcname="empty", recursive=False)
        archive.add(source / "hello.txt", arcname="hello.txt", recursive=False)
        archive.add(source / "nested" / "deep.txt", arcname="nested/deep.txt", recursive=False)


@pytest.fixture()
def fake_patool(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str, str]]:
    calls: list[tuple[str, str, str]] = []

    def fake_repack_archive(source: str, dest: str, **kwargs: object) -> None:
        calls.append(("repack", source, dest))
        output = Path(dest)
        if output.suffix == ".zip":
            create_zip(output)
        elif output.suffix == ".tar":
            create_tar(output)
        else:
            create_tar(output, "w:gz")

    def fake_create_archive(dest: str, filenames: tuple[str, ...], **kwargs: object) -> None:
        calls.append(("create", filenames[0], dest))
        output = Path(dest)
        if output.suffix == ".zip":
            create_zip(output)
        elif output.suffix == ".tar":
            create_tar(output)
        else:
            create_tar(output, "w:gz")

    monkeypatch.setattr(archives.patoolib, "repack_archive", fake_repack_archive)
    monkeypatch.setattr(archives.patoolib, "create_archive", fake_create_archive)
    return calls


def test_convert_zip_to_tar_uses_patool_repack(fake_patool: list[tuple[str, str, str]], tmp_path: Path) -> None:
    dest = tmp_path / "out.tar"

    assert convert(FIXTURES / "archive.zip", dest) == [dest]

    assert fake_patool == [("repack", str(FIXTURES / "archive.zip"), str(dest))]
    assert tar_names(dest) == ["empty", "hello.txt", "nested/deep.txt"]


def test_convert_tar_to_zip_uses_patool_repack(fake_patool: list[tuple[str, str, str]], tmp_path: Path) -> None:
    dest = tmp_path / "out.zip"

    assert convert(FIXTURES / "archive.tar", dest) == [dest]

    assert fake_patool == [("repack", str(FIXTURES / "archive.tar"), str(dest))]
    assert zip_names(dest) == ["empty/", "hello.txt", "nested/deep.txt"]


def test_convert_tar_gz_to_zip(fake_patool: list[tuple[str, str, str]], tmp_path: Path) -> None:
    dest = tmp_path / "out.zip"

    assert convert(FIXTURES / "archive.tar.gz", dest) == [dest]

    assert fake_patool == [("repack", str(FIXTURES / "archive.tar.gz"), str(dest))]
    assert zip_names(dest) == ["empty/", "hello.txt", "nested/deep.txt"]


def test_convert_tgz_to_zip(fake_patool: list[tuple[str, str, str]], tmp_path: Path) -> None:
    dest = tmp_path / "out.zip"

    assert convert(FIXTURES / "archive.tgz", dest) == [dest]

    assert fake_patool == [("repack", str(FIXTURES / "archive.tgz"), str(dest))]
    assert zip_names(dest) == ["empty/", "hello.txt", "nested/deep.txt"]


def test_convert_rar_to_zip_uses_patool_repack(fake_patool: list[tuple[str, str, str]], tmp_path: Path) -> None:
    dest = tmp_path / "out.zip"

    assert convert(FIXTURES / "archive.rar", dest) == [dest]

    assert fake_patool == [("repack", str(FIXTURES / "archive.rar"), str(dest))]
    assert zip_names(dest) == ["empty/", "hello.txt", "nested/deep.txt"]


def test_pack_directory_to_zip_uses_patool_create(fake_patool: list[tuple[str, str, str]], tmp_path: Path) -> None:
    source = tmp_path / "source"
    (source / "nested").mkdir(parents=True)
    (source / "empty").mkdir()
    (source / "hello.txt").write_text("hello\n", encoding="utf-8")
    (source / "nested" / "deep.txt").write_text("deep\n", encoding="utf-8")
    dest = tmp_path / "out.zip"

    assert convert(source, dest) == [dest]

    assert fake_patool == [("create", str(source), str(dest))]
    assert zip_names(dest) == ["empty/", "hello.txt", "nested/deep.txt"]


def test_pack_directory_to_tar_gz_uses_patool_create(fake_patool: list[tuple[str, str, str]], tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "hello.txt").write_text("hello\n", encoding="utf-8")
    dest = tmp_path / "out.tar.gz"

    assert convert(source, dest) == [dest]

    assert fake_patool == [("create", str(source), str(dest))]
    assert tar_names(dest) == ["empty", "hello.txt", "nested/deep.txt"]


def test_directory_archive_conversion_filters_source_extension(
    fake_patool: list[tuple[str, str, str]],
    tmp_path: Path,
) -> None:
    source_dir = tmp_path / "source"
    dest_dir = tmp_path / "dest"
    source_dir.mkdir()
    shutil.copy(FIXTURES / "archive.zip", source_dir / "first.zip")
    shutil.copy(FIXTURES / "archive.zip", source_dir / "second.zip")
    shutil.copy(FIXTURES / "archive.tar", source_dir / "ignored.tar")

    outputs = convert(source_dir, dest_dir, src_ext="zip", dst_ext="tar")

    assert outputs == [dest_dir / "first.tar", dest_dir / "second.tar"]
    assert fake_patool == [
        ("repack", str(source_dir / "first.zip"), str(dest_dir / "first.tar")),
        ("repack", str(source_dir / "second.zip"), str(dest_dir / "second.tar")),
    ]


def test_rar_output_is_rejected(fake_patool: list[tuple[str, str, str]], tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="RAR output is not supported"):
        convert(FIXTURES / "archive.zip", tmp_path / "out.rar")
    assert fake_patool == []


def test_patool_failure_raises_clear_error(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    def fail_repack_archive(source: str, dest: str, **kwargs: object) -> None:
        raise RuntimeError("missing backend")

    monkeypatch.setattr(archives.patoolib, "repack_archive", fail_repack_archive)

    with pytest.raises(ValueError, match="Archive conversion failed"):
        convert(FIXTURES / "archive.zip", tmp_path / "out.tar")


def test_cli_converts_archive_and_prints_output_path(
    fake_patool: list[tuple[str, str, str]],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    dest = tmp_path / "out.zip"

    assert main([str(FIXTURES / "archive.tar"), str(dest)]) == 0

    captured = capsys.readouterr()
    assert captured.out == f"{dest}\n"
    assert captured.err == ""
    assert zip_names(dest) == ["empty/", "hello.txt", "nested/deep.txt"]


def test_cross_domain_archive_conversion_raises_clear_error(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Unsupported conversion from .zip to .json"):
        convert(FIXTURES / "archive.zip", tmp_path / "out.json")


def test_archive_conversion_rejects_image_options(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Image options are only supported"):
        convert(FIXTURES / "archive.zip", tmp_path / "out.tar", width=100)


def test_archive_fixtures_are_valid() -> None:
    assert zip_names(FIXTURES / "archive.zip") == ["empty/", "hello.txt", "nested/deep.txt"]
    assert tar_names(FIXTURES / "archive.tar") == ["empty", "hello.txt", "nested/deep.txt"]
    assert tar_names(FIXTURES / "archive.tar.gz") == ["empty", "hello.txt", "nested/deep.txt"]
    assert tar_names(FIXTURES / "archive.tgz") == ["empty", "hello.txt", "nested/deep.txt"]
    assert (FIXTURES / "archive.rar").read_bytes().startswith(b"Rar!")
