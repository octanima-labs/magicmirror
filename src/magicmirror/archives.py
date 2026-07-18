from pathlib import Path

import patoolib


SUPPORTED_FORMATS = {
    ".rar": "rar",
    ".tar": "tar",
    ".tar.gz": "gztar",
    ".tgz": "gztar",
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
    dest_format = _resolve_format(dst_ext, _archive_suffix(dest_path), "destination")
    _reject_rar_output(dest_format)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    _remove_existing_file(dest_path)

    try:
        patoolib.create_archive(
            str(dest_path),
            (str(source_path),),
            verbosity=-1,
            interactive=False,
            format=dest_format,
        )
    except Exception as error:
        raise ValueError(f"Archive creation failed for {source_path} -> {dest_path}: {error}") from error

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
    dest_format = _resolve_format(dst_ext, _archive_suffix(dest_path), "destination")
    _reject_rar_output(dest_format)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    _remove_existing_file(dest_path)

    try:
        patoolib.repack_archive(
            str(source_path),
            str(dest_path),
            verbosity=-1,
            interactive=False,
        )
    except Exception as error:
        raise ValueError(f"Archive conversion failed for {source_path} -> {dest_path}: {error}") from error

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
    _reject_rar_output(SUPPORTED_FORMATS[dest_ext])
    dest_path.mkdir(parents=True, exist_ok=True)

    outputs: list[Path] = []
    for archive_path in sorted(source_path.iterdir()):
        if archive_path.is_file() and _archive_suffix(archive_path) == source_ext:
            output_path = dest_path / f"{_archive_stem(archive_path)}{dest_ext}"
            convert_single(archive_path, output_path, src_ext=source_ext, dst_ext=dest_ext)
            outputs.append(output_path)

    return outputs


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


def _reject_rar_output(dest_format: str) -> None:
    if dest_format == "rar":
        raise ValueError("RAR output is not supported")


def _remove_existing_file(path: Path) -> None:
    if path.exists():
        path.unlink()
