from pathlib import Path

from magicmirror import archives, images, serialization


IMAGE_EXTENSIONS = frozenset(images.SUPPORTED_FORMATS)
SERIALIZATION_EXTENSIONS = frozenset(serialization.SUPPORTED_FORMATS)
ARCHIVE_EXTENSIONS = frozenset(archives.SUPPORTED_FORMATS)


def convert(
    source: str | Path,
    dest: str | Path,
    *,
    src_ext: str | None = None,
    dst_ext: str | None = None,
    width: int | None = None,
    height: int | None = None,
    scale: float | None = None,
    quality: int | None = None,
) -> list[Path]:
    source_path = Path(source)
    dest_path = Path(dest)

    if not source_path.exists():
        raise FileNotFoundError(source)
    if source_path.is_dir() and src_ext is None:
        dest_ext = _normalize_ext(dst_ext if dst_ext is not None else _path_ext(dest_path), "destination")
        if dest_ext in ARCHIVE_EXTENSIONS:
            _reject_image_options(width=width, height=height, scale=scale, quality=quality)
            return archives.convert(source_path, dest_path, dst_ext=dest_ext)

    source_ext, dest_ext = _resolve_extensions(source_path, dest_path, src_ext, dst_ext)

    if source_ext in IMAGE_EXTENSIONS and dest_ext in IMAGE_EXTENSIONS:
        return images.convert(
            source_path,
            dest_path,
            src_ext=source_ext,
            dst_ext=dest_ext,
            width=width,
            height=height,
            scale=scale,
            quality=quality,
        )
    if source_ext in SERIALIZATION_EXTENSIONS and dest_ext in SERIALIZATION_EXTENSIONS:
        _reject_image_options(width=width, height=height, scale=scale, quality=quality)
        return serialization.convert(source_path, dest_path, src_ext=source_ext, dst_ext=dest_ext)
    if source_ext in ARCHIVE_EXTENSIONS and dest_ext in ARCHIVE_EXTENSIONS:
        _reject_image_options(width=width, height=height, scale=scale, quality=quality)
        return archives.convert(source_path, dest_path, src_ext=source_ext, dst_ext=dest_ext)

    raise ValueError(f"Unsupported conversion from {source_ext} to {dest_ext}")


def _resolve_extensions(
    source: Path,
    dest: Path,
    src_ext: str | None,
    dst_ext: str | None,
) -> tuple[str, str]:
    if source.is_dir():
        if src_ext is None:
            raise ValueError("Directory conversion requires src_ext")
        if dst_ext is None:
            raise ValueError("Directory conversion requires dst_ext")
        return _normalize_ext(src_ext, "source"), _normalize_ext(dst_ext, "destination")

    source_ext = src_ext if src_ext is not None else _path_ext(source)
    dest_ext = dst_ext if dst_ext is not None else _path_ext(dest)
    if not source_ext:
        raise ValueError("Missing source extension")
    if not dest_ext:
        raise ValueError("Missing destination extension")

    return _normalize_ext(source_ext, "source"), _normalize_ext(dest_ext, "destination")


def _normalize_ext(ext: str, label: str) -> str:
    normalized = ext.lower()
    if not normalized.startswith("."):
        normalized = f".{normalized}"
    if normalized == ".gz":
        normalized = ".tar.gz"
    if normalized not in IMAGE_EXTENSIONS and normalized not in SERIALIZATION_EXTENSIONS and normalized not in ARCHIVE_EXTENSIONS:
        supported = ", ".join(sorted(IMAGE_EXTENSIONS | SERIALIZATION_EXTENSIONS | ARCHIVE_EXTENSIONS))
        raise ValueError(f"Unsupported {label} extension {ext!r}; supported: {supported}")
    return normalized


def _path_ext(path: Path) -> str:
    suffixes = [suffix.lower() for suffix in path.suffixes]
    if suffixes[-2:] == [".tar", ".gz"]:
        return ".tar.gz"
    return path.suffix


def _reject_image_options(
    *,
    width: int | None = None,
    height: int | None = None,
    scale: float | None = None,
    quality: int | None = None,
) -> None:
    if any(option is not None for option in [width, height, scale, quality]):
        raise ValueError("Image options are only supported for image conversions")
