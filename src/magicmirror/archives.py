import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from zipfile import ZipInfo

from magicmirror import deps


SUPPORTED_FORMATS = {
    ".tar": "tar",
    ".tar.gz": "tar.gz",
    ".tgz": "tar.gz",
    ".zip": "zip",
}


def convert(
    source: str | Path,
    dest: str | Path,
    *,
    src_ext: str | None = None,
    dst_ext: str | None = None,
) -> list[Path]:
    source_path = Path(source)
    dest_path = Path(dest)

    if not source_path.exists():
        raise FileNotFoundError(source)
    if source_path.is_dir() and src_ext is None:
        return [pack_dir(source_path, dest_path, dst_ext=dst_ext)]
    if source_path.is_dir():
        return convert_dir(source_path, dest_path, src_ext=src_ext, dst_ext=dst_ext)
    if source_path.is_file():
        return [convert_single(source_path, dest_path, src_ext=src_ext, dst_ext=dst_ext)]

    raise ValueError(f"Unsupported source path: {source_path}")


def pack_dir(source: str | Path, dest: str | Path, *, dst_ext: str | None = None) -> Path:
    source_path = Path(source)
    dest_path = Path(dest)
    _resolve_format(dst_ext, _archive_suffix(dest_path), "destination")
    _load_zipperzero().ZipperZero.create(source_path, dest_path, force=True)
    return dest_path


def convert_single(
    source: str | Path,
    dest: str | Path,
    *,
    src_ext: str | None = None,
    dst_ext: str | None = None,
) -> Path:
    source_path = Path(source)
    dest_path = Path(dest)

    if dest_path.exists() and dest_path.is_dir():
        raise IsADirectoryError(dest_path)

    _resolve_format(src_ext, _archive_suffix(source_path), "source")
    _resolve_format(dst_ext, _archive_suffix(dest_path), "destination")
    dest_path.parent.mkdir(parents=True, exist_ok=True)

    zipperzero = _load_zipperzero()
    with TemporaryDirectory() as temp_dir:
        staged = Path(temp_dir) / "archive"
        staged.mkdir()
        _extract_safe_members(zipperzero, source_path, staged)
        zipperzero.ZipperZero.create(staged, dest_path, force=True)

    return dest_path


def convert_dir(
    source: str | Path,
    dest: str | Path,
    *,
    src_ext: str | None = None,
    dst_ext: str | None = None,
) -> list[Path]:
    source_path = Path(source)
    dest_path = Path(dest)

    if dest_path.exists() and not dest_path.is_dir():
        raise NotADirectoryError(dest_path)
    if src_ext is None:
        raise ValueError("Directory conversion requires src_ext")
    if dst_ext is None:
        raise ValueError("Directory conversion requires dst_ext")

    source_ext = _normalize_supported_ext(src_ext, "source")
    dest_ext = _normalize_supported_ext(dst_ext, "destination")
    dest_path.mkdir(parents=True, exist_ok=True)

    outputs: list[Path] = []
    for archive_path in sorted(source_path.iterdir()):
        if archive_path.is_file() and _archive_suffix(archive_path) == source_ext:
            output_path = dest_path / f"{_archive_stem(archive_path)}{dest_ext}"
            convert_single(archive_path, output_path, src_ext=source_ext, dst_ext=dest_ext)
            outputs.append(output_path)

    return outputs


def _extract_safe_members(zipperzero: ModuleType, source: Path, dest: Path) -> None:
    with zipperzero.ZipperZero(source) as archive:
        if archive.format == "zip":
            _extract_zip_members(zipperzero, archive.archive.infolist(), archive.archive, dest)
        else:
            _extract_tar_members(zipperzero, archive.archive.getmembers(), archive.archive, dest)


def _extract_zip_members(
    zipperzero: ModuleType,
    members: list[ZipInfo],
    archive,
    dest: Path,
) -> None:
    for member in members:
        name = member.filename
        if not _is_safe_member(zipperzero, name):
            continue

        target = dest / name
        if member.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue

        target.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(member) as source_file, target.open("wb") as output_file:
            shutil.copyfileobj(source_file, output_file)


def _extract_tar_members(zipperzero: ModuleType, members, archive, dest: Path) -> None:
    for member in members:
        if not _is_safe_member(zipperzero, member.name):
            continue
        if member.issym() or member.islnk() or not (member.isfile() or member.isdir()):
            continue

        target = dest / member.name
        if member.isdir():
            target.mkdir(parents=True, exist_ok=True)
            continue

        extracted = archive.extractfile(member)
        if extracted is None:
            continue

        target.parent.mkdir(parents=True, exist_ok=True)
        with extracted, target.open("wb") as output_file:
            shutil.copyfileobj(extracted, output_file)


def _is_safe_member(zipperzero: ModuleType, name: str) -> bool:
    return bool(zipperzero._safe_member_name(name))


def _resolve_format(explicit_ext: str | None, path_ext: str, label: str) -> str:
    ext = explicit_ext if explicit_ext is not None else path_ext
    if not ext:
        raise ValueError(f"Missing {label} extension")
    return SUPPORTED_FORMATS[_normalize_supported_ext(ext, label)]


def _normalize_supported_ext(ext: str, label: str) -> str:
    normalized = ext.lower()
    if not normalized.startswith("."):
        normalized = f".{normalized}"
    if normalized == ".gz":
        normalized = ".tar.gz"
    if normalized not in SUPPORTED_FORMATS:
        supported = ", ".join(sorted(SUPPORTED_FORMATS))
        raise ValueError(f"Unsupported {label} extension {ext!r}; supported: {supported}")
    return normalized


def _archive_suffix(path: Path) -> str:
    suffixes = [suffix.lower() for suffix in path.suffixes]
    if suffixes[-2:] == [".tar", ".gz"]:
        return ".tar.gz"
    return path.suffix.lower()


def _archive_stem(path: Path) -> str:
    suffix = _archive_suffix(path)
    return path.name[: -len(suffix)] if suffix else path.stem


def _load_zipperzero() -> ModuleType:
    return deps.load_zipperzero()
