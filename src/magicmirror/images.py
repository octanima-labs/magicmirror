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
    width: int | None = None,
    height: int | None = None,
    scale: float | None = None,
    quality: int | None = None,
) -> list[Path]:
    source_path = Path(source)
    dest_path = Path(dest)

    if not source_path.exists():
        raise FileNotFoundError(source)
    if source_path.is_dir():
        return convert_dir(
            source_path,
            dest_path,
            src_ext=src_ext,
            dst_ext=dst_ext,
            width=width,
            height=height,
            scale=scale,
            quality=quality,
        )
    if source_path.is_file():
        return [
            convert_single(
                source_path,
                dest_path,
                src_ext=src_ext,
                dst_ext=dst_ext,
                width=width,
                height=height,
                scale=scale,
                quality=quality,
            )
        ]

    raise ValueError(f"Unsupported source path: {source_path}")


def convert_single(
    source: str | Path,
    dest: str | Path,
    *,
    src_ext: str | None = None,
    dst_ext: str | None = None,
    width: int | None = None,
    height: int | None = None,
    scale: float | None = None,
    quality: int | None = None,
) -> Path:
    source_path = Path(source)
    dest_path = Path(dest)

    if dest_path.exists() and dest_path.is_dir():
        raise IsADirectoryError(dest_path)

    _resolve_format(src_ext, source_path.suffix, "source")
    dest_format = _resolve_format(dst_ext, dest_path.suffix, "destination")
    _validate_options(dest_format, width=width, height=height, scale=scale, quality=quality)
    dest_path.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(source_path) as image:
        prepared = _prepare_image(image, dest_format, width=width, height=height, scale=scale)
        prepared.save(dest_path, dest_format, **_save_options(dest_format, quality))

    return dest_path


def convert_dir(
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

    if dest_path.exists() and not dest_path.is_dir():
        raise NotADirectoryError(dest_path)
    if src_ext is None:
        raise ValueError("Directory conversion requires src_ext")
    if dst_ext is None:
        raise ValueError("Directory conversion requires dst_ext")

    source_ext = _normalize_supported_ext(src_ext, "source")
    dest_ext = _normalize_supported_ext(dst_ext, "destination")
    dest_format = SUPPORTED_FORMATS[dest_ext]
    _validate_options(dest_format, width=width, height=height, scale=scale, quality=quality)
    dest_path.mkdir(parents=True, exist_ok=True)

    outputs: list[Path] = []
    for image_path in sorted(source_path.iterdir()):
        if image_path.is_file() and image_path.suffix.lower() == source_ext:
            output_path = dest_path / f"{image_path.stem}{dest_ext}"
            with Image.open(image_path) as image:
                prepared = _prepare_image(image, dest_format, width=width, height=height, scale=scale)
                prepared.save(output_path, dest_format, **_save_options(dest_format, quality))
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


def _prepare_image(
    image: Image.Image,
    dest_format: str,
    *,
    width: int | None = None,
    height: int | None = None,
    scale: float | None = None,
) -> Image.Image:
    image = _resize_image(image, width=width, height=height, scale=scale)
    if dest_format == "JPEG" and image.mode in {"RGBA", "LA", "P"}:
        return image.convert("RGB")
    return image


def _resize_image(
    image: Image.Image,
    *,
    width: int | None = None,
    height: int | None = None,
    scale: float | None = None,
) -> Image.Image:
    size = _target_size(image.size, width=width, height=height, scale=scale)
    if size is None or size == image.size:
        return image.copy()
    return image.resize(size, Image.Resampling.LANCZOS)


def _target_size(
    original_size: tuple[int, int],
    *,
    width: int | None = None,
    height: int | None = None,
    scale: float | None = None,
) -> tuple[int, int] | None:
    original_width, original_height = original_size
    if scale is not None:
        return max(1, round(original_width * scale)), max(1, round(original_height * scale))
    if width is not None and height is not None:
        return width, height
    if width is not None:
        return width, max(1, round(original_height * (width / original_width)))
    if height is not None:
        return max(1, round(original_width * (height / original_height))), height
    return None


def _validate_options(
    dest_format: str,
    *,
    width: int | None = None,
    height: int | None = None,
    scale: float | None = None,
    quality: int | None = None,
) -> None:
    if scale is not None and (width is not None or height is not None):
        raise ValueError("scale cannot be combined with width or height")
    if width is not None and width <= 0:
        raise ValueError("width must be greater than 0")
    if height is not None and height <= 0:
        raise ValueError("height must be greater than 0")
    if scale is not None and scale <= 0:
        raise ValueError("scale must be greater than 0")
    if quality is not None:
        if not 1 <= quality <= 100:
            raise ValueError("quality must be between 1 and 100")
        if dest_format not in {"JPEG", "WEBP"}:
            raise ValueError("quality is only supported for JPG/JPEG and WEBP output")


def _save_options(dest_format: str, quality: int | None) -> dict[str, int]:
    if quality is None or dest_format not in {"JPEG", "WEBP"}:
        return {}
    return {"quality": quality}
