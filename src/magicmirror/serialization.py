import json
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any

import tomli_w
import xmltodict
import yaml


SUPPORTED_FORMATS = {
    ".json": "json",
    ".toml": "toml",
    ".xml": "xml",
    ".yaml": "yaml",
    ".yml": "yaml",
}

Loader = Callable[[str], Any]
Dumper = Callable[[Any], str]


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

    source_format = _resolve_format(src_ext, source_path.suffix, "source")
    dest_format = _resolve_format(dst_ext, dest_path.suffix, "destination")
    dest_path.parent.mkdir(parents=True, exist_ok=True)

    data = _load(source_path, source_format)
    dest_path.write_text(_dump(data, dest_format), encoding="utf-8")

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
    source_format = SUPPORTED_FORMATS[source_ext]
    dest_format = SUPPORTED_FORMATS[dest_ext]
    dest_path.mkdir(parents=True, exist_ok=True)

    outputs: list[Path] = []
    for source_file in sorted(source_path.iterdir()):
        if source_file.is_file() and source_file.suffix.lower() == source_ext:
            output_path = dest_path / f"{source_file.stem}{dest_ext}"
            data = _load(source_file, source_format)
            output_path.write_text(_dump(data, dest_format), encoding="utf-8")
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


def _load(path: Path, source_format: str) -> Any:
    text = path.read_text(encoding="utf-8")
    loaders: dict[str, Loader] = {
        "json": json.loads,
        "toml": tomllib.loads,
        "xml": xmltodict.parse,
        "yaml": yaml.safe_load,
    }
    return loaders[source_format](text)


def _dump(data: Any, dest_format: str) -> str:
    dumpers: dict[str, Dumper] = {
        "json": _dump_json,
        "toml": tomli_w.dumps,
        "xml": _dump_xml,
        "yaml": _dump_yaml,
    }
    return dumpers[dest_format](data)


def _dump_json(data: Any) -> str:
    return f"{json.dumps(data, ensure_ascii=False, indent=2)}\n"


def _dump_yaml(data: Any) -> str:
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False)


def _dump_xml(data: Any) -> str:
    return xmltodict.unparse(_ensure_xml_root(data), pretty=True)


def _ensure_xml_root(data: Any) -> dict[str, Any]:
    if isinstance(data, dict) and len(data) == 1:
        return data
    return {"root": data}
