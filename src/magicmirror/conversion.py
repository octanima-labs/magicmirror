from pathlib import Path

from magicmirror import images, serialization


IMAGE_EXTENSIONS = frozenset(images.SUPPORTED_FORMATS)
SERIALIZATION_EXTENSIONS = frozenset(serialization.SUPPORTED_FORMATS)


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
    source_ext, dest_ext = _resolve_extensions(source_path, dest_path, src_ext, dst_ext)

    if source_ext in IMAGE_EXTENSIONS and dest_ext in IMAGE_EXTENSIONS:
        return images.convert(source_path, dest_path, src_ext=source_ext, dst_ext=dest_ext)
    if source_ext in SERIALIZATION_EXTENSIONS and dest_ext in SERIALIZATION_EXTENSIONS:
        return serialization.convert(source_path, dest_path, src_ext=source_ext, dst_ext=dest_ext)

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

    source_ext = src_ext if src_ext is not None else source.suffix
    dest_ext = dst_ext if dst_ext is not None else dest.suffix
    if not source_ext:
        raise ValueError("Missing source extension")
    if not dest_ext:
        raise ValueError("Missing destination extension")

    return _normalize_ext(source_ext, "source"), _normalize_ext(dest_ext, "destination")


def _normalize_ext(ext: str, label: str) -> str:
    normalized = ext.lower()
    if not normalized.startswith("."):
        normalized = f".{normalized}"
    if normalized not in IMAGE_EXTENSIONS and normalized not in SERIALIZATION_EXTENSIONS:
        supported = ", ".join(sorted(IMAGE_EXTENSIONS | SERIALIZATION_EXTENSIONS))
        raise ValueError(f"Unsupported {label} extension {ext!r}; supported: {supported}")
    return normalized
