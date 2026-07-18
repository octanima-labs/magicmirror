from pathlib import Path

from PIL import Image


SUPPORTED_FORMATS = {
    ".png": "PNG",
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".webp": "WEBP",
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
    if source_path.is_dir():
        return convert_dir(source_path, dest_path, src_ext=src_ext, dst_ext=dst_ext)
    if source_path.is_file():
        return [convert_single(source_path, dest_path, src_ext=src_ext, dst_ext=dst_ext)]

    raise ValueError(f"Unsupported source path: {source_path}")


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

    _resolve_format(src_ext, source_path.suffix, "source")
    dest_format = _resolve_format(dst_ext, dest_path.suffix, "destination")
    dest_path.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(source_path) as image:
        _prepare_image(image, dest_format).save(dest_path, dest_format)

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
    dest_format = SUPPORTED_FORMATS[dest_ext]
    dest_path.mkdir(parents=True, exist_ok=True)

    outputs: list[Path] = []
    for image_path in sorted(source_path.iterdir()):
        if image_path.is_file() and image_path.suffix.lower() == source_ext:
            output_path = dest_path / f"{image_path.stem}{dest_ext}"
            with Image.open(image_path) as image:
                _prepare_image(image, dest_format).save(output_path, dest_format)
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
    if normalized not in SUPPORTED_FORMATS:
        supported = ", ".join(sorted(SUPPORTED_FORMATS))
        raise ValueError(f"Unsupported {label} extension {ext!r}; supported: {supported}")
    return normalized


def _prepare_image(image: Image.Image, dest_format: str) -> Image.Image:
    if dest_format == "JPEG" and image.mode in {"RGBA", "LA", "P"}:
        return image.convert("RGB")
    return image
