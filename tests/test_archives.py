import tarfile
from pathlib import Path
from zipfile import ZipFile

import pytest

from magicmirror import convert
from magicmirror import deps
from magicmirror.cli import main


FIXTURES = Path(__file__).parent / "fixtures"

FAKE_ZIPPERZERO = r'''
from pathlib import Path, PurePosixPath, PureWindowsPath
import tarfile
from zipfile import ZIP_DEFLATED, ZipFile, is_zipfile


def _safe_member_name(name):
    if not name or "\x00" in name:
        return False
    posix_path = PurePosixPath(name)
    windows_path = PureWindowsPath(name)
    if posix_path.is_absolute() or windows_path.is_absolute() or windows_path.drive:
        return False
    return ".." not in posix_path.parts and ".." not in windows_path.parts


def _output_format(path):
    suffixes = [suffix.lower() for suffix in Path(path).suffixes]
    if suffixes[-2:] == [".tar", ".gz"] or Path(path).suffix.lower() == ".tgz":
        return "tar.gz"
    if Path(path).suffix.lower() == ".tar":
        return "tar"
    return "zip"


class ZipperZero:
    def __init__(self, path):
        self.path = Path(path)
        if is_zipfile(self.path):
            self.format = "zip"
            self.archive = ZipFile(self.path)
        elif tarfile.is_tarfile(self.path):
            self.format = "tar"
            self.archive = tarfile.open(self.path, "r:*")
        else:
            raise ValueError(f"Unsupported archive format: {path}")

    def close(self):
        self.archive.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False

    @classmethod
    def create(cls, source_path, output_path=None, force=False, compress_level=None):
        source = Path(source_path)
        output = Path(output_path) if output_path is not None else source.with_suffix(".zip")
        output.parent.mkdir(parents=True, exist_ok=True)
        if output.exists() and not force:
            raise ValueError(f"Output file already exists: {output}")
        archive_format = _output_format(output)
        if archive_format == "zip":
            with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
                _write_zip(archive, source)
            return output

        mode = "w:gz" if archive_format == "tar.gz" else "w"
        with tarfile.open(output, mode) as archive:
            _write_tar(archive, source)
        return output


def _iter_source(source):
    if source.is_file():
        yield source, source.name
        return
    for path in sorted(source.rglob("*")):
        yield path, path.relative_to(source).as_posix()


def _write_zip(archive, source):
    for path, name in _iter_source(source):
        if path.is_dir():
            if not any(path.iterdir()):
                archive.write(path, f"{name}/")
        elif path.is_file():
            archive.write(path, name)


def _write_tar(archive, source):
    for path, name in _iter_source(source):
        if path.is_dir():
            if not any(path.iterdir()):
                archive.add(path, arcname=name, recursive=False)
        elif path.is_file():
            archive.add(path, arcname=name, recursive=False)
'''


@pytest.fixture()
def fake_zipperzero(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    tool_path = tmp_path / "tools" / "zipperzero.py"
    tool_path.parent.mkdir()
    tool_path.write_text(FAKE_ZIPPERZERO, encoding="utf-8")
    monkeypatch.setattr(deps, "ZIPPERZERO_PATH", tool_path)
    monkeypatch.setattr(deps, "TOOLS_DIR", tool_path.parent)
    return tool_path


def zip_names(path: Path) -> list[str]:
    with ZipFile(path) as archive:
        return sorted(archive.namelist())


def tar_names(path: Path) -> list[str]:
    with tarfile.open(path, "r:*") as archive:
        return sorted(archive.getnames())


def test_convert_zip_to_tar_preserves_paths(fake_zipperzero: Path, tmp_path: Path) -> None:
    dest = tmp_path / "out.tar"

    assert convert(FIXTURES / "archive.zip", dest) == [dest]

    assert tar_names(dest) == ["empty", "hello.txt", "nested/deep.txt"]


def test_convert_tar_to_zip_preserves_paths(fake_zipperzero: Path, tmp_path: Path) -> None:
    dest = tmp_path / "out.zip"

    assert convert(FIXTURES / "archive.tar", dest) == [dest]

    assert zip_names(dest) == ["empty/", "hello.txt", "nested/deep.txt"]


def test_convert_tar_gz_to_zip(fake_zipperzero: Path, tmp_path: Path) -> None:
    dest = tmp_path / "out.zip"

    assert convert(FIXTURES / "archive.tar.gz", dest) == [dest]

    assert zip_names(dest) == ["empty/", "hello.txt", "nested/deep.txt"]


def test_convert_tgz_to_zip(fake_zipperzero: Path, tmp_path: Path) -> None:
    dest = tmp_path / "out.zip"

    assert convert(FIXTURES / "archive.tgz", dest) == [dest]

    assert zip_names(dest) == ["empty/", "hello.txt", "nested/deep.txt"]


def test_pack_directory_to_zip(fake_zipperzero: Path, tmp_path: Path) -> None:
    source = tmp_path / "source"
    (source / "nested").mkdir(parents=True)
    (source / "empty").mkdir()
    (source / "hello.txt").write_text("hello\n", encoding="utf-8")
    (source / "nested" / "deep.txt").write_text("deep\n", encoding="utf-8")
    dest = tmp_path / "out.zip"

    assert convert(source, dest) == [dest]

    assert zip_names(dest) == ["empty/", "hello.txt", "nested/deep.txt"]


def test_pack_directory_to_tar_gz(fake_zipperzero: Path, tmp_path: Path) -> None:
    source = tmp_path / "source"
    (source / "nested").mkdir(parents=True)
    (source / "hello.txt").write_text("hello\n", encoding="utf-8")
    (source / "nested" / "deep.txt").write_text("deep\n", encoding="utf-8")
    dest = tmp_path / "out.tar.gz"

    assert convert(source, dest) == [dest]

    assert tar_names(dest) == ["hello.txt", "nested/deep.txt"]


def test_unsafe_zip_members_are_skipped(fake_zipperzero: Path, tmp_path: Path) -> None:
    source = tmp_path / "unsafe.zip"
    dest = tmp_path / "out.zip"
    with ZipFile(source, "w") as archive:
        archive.writestr("safe.txt", "safe\n")
        archive.writestr("../evil.txt", "evil\n")

    assert convert(source, dest) == [dest]

    assert zip_names(dest) == ["safe.txt"]


def test_auto_downloads_missing_zipperzero(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    tool_path = tmp_path / "tools" / "zipperzero.py"
    monkeypatch.setattr(deps, "ZIPPERZERO_PATH", tool_path)
    monkeypatch.setattr(deps, "TOOLS_DIR", tool_path.parent)

    def fake_install_deps() -> Path:
        tool_path.parent.mkdir()
        tool_path.write_text(FAKE_ZIPPERZERO, encoding="utf-8")
        return tool_path

    monkeypatch.setattr(deps, "install_deps", fake_install_deps)
    dest = tmp_path / "out.zip"

    assert convert(FIXTURES / "archive.tar", dest) == [dest]
    assert tool_path.exists()
    assert zip_names(dest) == ["empty/", "hello.txt", "nested/deep.txt"]


def test_cli_converts_archive_and_prints_output_path(
    fake_zipperzero: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    dest = tmp_path / "out.zip"

    assert main([str(FIXTURES / "archive.tar"), str(dest)]) == 0

    captured = capsys.readouterr()
    assert captured.out == f"{dest}\n"
    assert captured.err == ""
    assert zip_names(dest) == ["empty/", "hello.txt", "nested/deep.txt"]


def test_cross_domain_archive_conversion_raises_clear_error(
    fake_zipperzero: Path,
    tmp_path: Path,
) -> None:
    with pytest.raises(ValueError, match="Unsupported conversion from .zip to .json"):
        convert(FIXTURES / "archive.zip", tmp_path / "out.json")


def test_archive_conversion_rejects_image_options(
    fake_zipperzero: Path,
    tmp_path: Path,
) -> None:
    with pytest.raises(ValueError, match="Image options are only supported"):
        convert(FIXTURES / "archive.zip", tmp_path / "out.tar", width=100)


def test_archive_fixtures_are_valid() -> None:
    assert zip_names(FIXTURES / "archive.zip") == ["empty/", "hello.txt", "nested/deep.txt"]
    assert tar_names(FIXTURES / "archive.tar") == ["empty", "hello.txt", "nested/deep.txt"]
    assert tar_names(FIXTURES / "archive.tar.gz") == ["empty", "hello.txt", "nested/deep.txt"]
    assert tar_names(FIXTURES / "archive.tgz") == ["empty", "hello.txt", "nested/deep.txt"]
